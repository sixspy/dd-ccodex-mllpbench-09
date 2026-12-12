"""接收管线：MLLP 解帧 → 字节级字符集守卫 → HL7 扫描 → 路由 → 落册。

关键约束（劈成半截的 UTF-8 姓名）：

* 守卫在**帧边界按原始字节**判定，先于任何 ``decode``，因此撕裂的多字节
  姓名不可能被悄悄替换符化后升入落地册。
* 判定无状态，双路并发投递同一撕裂帧时两边得到同一结论，绝不出现
  「一边落册、一边拒收」的两套结局。
* 整机只走一条选定的口径（甲 ``reject`` 硬拒 / 乙 ``quarantine`` 冻结），
  逐条消息单一结局，绝不并用。
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from mllpbench.encoding.charset_guard import (
    CharsetVerdict,
    inspect_payload,
    inspect_text,
    normalize_charset,
)
from mllpbench.framing.mllp_codec import MllpFrame, MllpFrameError, unwrap_lenient, wrap_hl7_body
from mllpbench.framing.stream_scanner import scan_stream
from mllpbench.hl7.scanner import Hl7Message, Hl7ScanError, scan_message
from mllpbench.hl7.validators import (
    validate_ack_code,
    validate_obr_chain,
    validate_pid_registered,
    validate_structure,
    validate_version,
)
from mllpbench.ledger.book import LandingBook
from mllpbench.ledger.status_codes import IN_TRANSIT, LANDED, QUARANTINED, REJECTED
from mllpbench.router.engine import RouterEngine
from mllpbench.settings import QUEUE_HARD_LIMIT, QUEUE_SOFT_LIMIT, UTF8_TORN_POLICY
from mllpbench.store.repos import (
    PatientRepo,
    QuarantineRepo,
    QueueStatsRepo,
    RejectRepo,
    dumps_issues,
)

_TORN_POLICIES = {"reject", "quarantine"}


def resolve_policy(policy: str | None = None) -> str:
    chosen = (policy or UTF8_TORN_POLICY or "reject").strip().lower()
    return chosen if chosen in _TORN_POLICIES else "reject"


def extract_declared_charset(payload: bytes) -> str:
    """从原始字节里尽力读出 MSH-18 字符集声明（只读 ASCII，安全）。"""
    head = payload[:2048].decode("latin-1")
    for line in head.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line.startswith("MSH") or len(line) < 4:
            continue
        sep = line[3]
        fields = line.split(sep)
        if len(fields) > 17:
            return fields[17].strip()
        return ""
    return ""


@dataclass
class IngestReport:
    frames: int = 0
    message_id: int | None = None
    control_id: str = ""
    status: str = ""
    issues: list[str] = field(default_factory=list)
    route_profile: str = ""
    next_hop: str = ""
    charset_code: str = ""
    charset_ok: bool = True
    charset_green: bool = False
    char_count: int | None = None
    torn_bytes: int = 0
    expected_bytes: int = 0
    error_offset: int | None = None
    policy: str = ""
    quarantine_id: int | None = None
    revision: int = 1
    reject_latency_ms: float = 0.0

    def charset_summary(self) -> dict:
        return {
            "code": self.charset_code,
            "ok": self.charset_ok,
            "green": self.charset_green,
            "char_count": self.char_count,
            "torn_bytes": self.torn_bytes,
            "expected_bytes": self.expected_bytes,
            "error_offset": self.error_offset,
        }


class IngestPipeline:
    def __init__(self, store, *, policy: str | None = None) -> None:
        self.store = store
        self.policy = resolve_policy(policy)
        self.book = LandingBook(store)
        self.patients = PatientRepo(store)
        self.rejects = RejectRepo(store)
        self.quarantine = QuarantineRepo(store)
        self.queue = QueueStatsRepo(store)
        self.router = RouterEngine()

    # ------------------------------------------------------------------ 字节入站
    def ingest_bytes(self, blob: bytes, *, source_facility: str = "LAB") -> list[IngestReport]:
        scan = scan_stream(blob)
        reports: list[IngestReport] = []
        for frame in scan.frames:
            reports.append(self.ingest_frame(frame, source_facility=source_facility))
        if scan.issues and not reports:
            rep = IngestReport(issues=scan.issues, policy=self.policy)
            reports.append(rep)
        return reports

    def ingest_frame(self, frame: MllpFrame, *, source_facility: str = "LAB") -> IngestReport:
        """先对原始帧载荷做字符集守卫，齐套才允许解码进入 HL7 扫描。"""
        declared = extract_declared_charset(frame.payload)
        verdict = inspect_payload(frame.payload, declared_charset=declared)
        if not verdict.green:
            return self._reject_torn(frame, verdict)
        text = frame.payload.decode(verdict.effective_charset)
        return self.ingest_text(
            text,
            source_facility=source_facility,
            verdict=verdict,
            frame=frame,
        )

    # ------------------------------------------------------------------ 文本入站
    def ingest_text(
        self,
        text: str,
        *,
        source_facility: str = "LAB",
        verdict: CharsetVerdict | None = None,
        frame: MllpFrame | None = None,
    ) -> IngestReport:
        report = IngestReport(policy=self.policy)
        if verdict is None:
            declared = extract_declared_charset(text.encode("utf-8", errors="replace"))
            verdict = inspect_text(text, declared_charset=declared)
            if not verdict.green:
                # 文本层已含替换符/不可编码字符：等同撕裂，不得落册。
                pseudo = frame or MllpFrame(payload=text.encode("utf-8", errors="replace"), raw=b"")
                return self._reject_torn(pseudo, verdict, control_hint=text)
        self._apply_verdict(report, verdict)

        try:
            msg = scan_message(text)
        except Hl7ScanError as err:
            report.issues.append(str(err))
            self.rejects.add("", "hl7_scan", str(err), charset_code=verdict.code)
            report.status = REJECTED
            return report

        control_id = msg.control_id()
        report.control_id = control_id
        report.issues.extend(msg.issues)
        report.issues.extend(validate_structure(msg))
        report.issues.extend(validate_version(msg))
        report.issues.extend(validate_pid_registered(msg, self.patients.all_ids()))
        report.issues.extend(validate_obr_chain(msg))
        decision = self.router.decide(msg, source_facility=source_facility)
        report.route_profile = decision.profile_code
        report.next_hop = decision.next_hop
        report.issues.extend(decision.issues)

        depth = self.book.messages.count_in_transit()
        self.queue.bump_depth(depth + 1)
        if depth >= QUEUE_SOFT_LIMIT:
            report.issues.append("quota_soft")
        if depth >= QUEUE_HARD_LIMIT:
            report.issues.append("quota_hard")

        status = IN_TRANSIT if decision.accepted else REJECTED
        if decision.accepted and not report.issues:
            status = LANDED
        stored_control = control_id or f"anon-{len(text)}"
        # 版本号下限取 MAX(revision)+1；INSERT 内部会再原子取 MAX 兜底，防并发重复。
        revision_floor = self.book.messages.max_revision(stored_control) + 1
        message_id = self.book.record_inbound(
            control_id=stored_control,
            message_type=msg.message_type(),
            payload_text=text,
            route_profile=decision.profile_code,
            status=status,
            issues_json=dumps_issues(report.issues),
            charset_code=verdict.code,
            charset_ok=verdict.ok,
            char_count=verdict.char_count,
            revision=revision_floor,
        )
        stored = self.book.messages.by_control_id(stored_control)
        report.revision = int(stored["revision"]) if stored else revision_floor
        report.message_id = message_id
        report.status = status
        if status == REJECTED:
            self.rejects.add(
                control_id,
                "route_or_validate",
                json.dumps(report.issues, ensure_ascii=False),
                charset_code=verdict.code,
            )
        return report

    # ------------------------------------------------------------------ 撕裂处理
    def _reject_torn(
        self,
        frame: MllpFrame,
        verdict: CharsetVerdict,
        *,
        control_hint: str | None = None,
    ) -> IngestReport:
        """撕裂帧的统一出口：按整机口径给出**唯一**结局。"""
        started = time.perf_counter()
        control_id = self._control_id_for_frame(frame, control_hint)
        report = IngestReport(
            control_id=control_id,
            policy=self.policy,
            issues=[],
        )
        self._apply_verdict(report, verdict)

        if self.policy == "quarantine":
            qid = self.quarantine.freeze(
                {
                    "control_id": control_id,
                    "version": 1,
                    "payload_bytes": frame.payload,
                    "byte_size": len(frame.payload),
                    "charset_code": verdict.code,
                    "error_offset": verdict.error_offset,
                    "torn_bytes": verdict.torn_bytes,
                    "expected_bytes": verdict.expected_bytes,
                    "reason": verdict.reason,
                    "state": "frozen",
                }
            )
            report.quarantine_id = qid
            report.status = QUARANTINED
            detail = json.dumps(
                {
                    "charset_code": verdict.code,
                    "error_offset": verdict.error_offset,
                    "torn_bytes": verdict.torn_bytes,
                    "expected_bytes": verdict.expected_bytes,
                    "quarantine_id": qid,
                    "reason": "原始撕裂帧已独立冻结，待值班补正后新版本落册",
                },
                ensure_ascii=False,
            )
        else:
            # 甲路径：无状态硬拒，正式落地册零增，拒收廊只留元数据（不留原字节）。
            report.status = REJECTED
            detail = json.dumps(
                {
                    "charset_code": verdict.code,
                    "error_offset": verdict.error_offset,
                    "torn_bytes": verdict.torn_bytes,
                    "expected_bytes": verdict.expected_bytes,
                    "reason": "多字节字符从中间被劈开，需上游重发合规字符集帧",
                },
                ensure_ascii=False,
            )

        # 拒收廊条目录库（乙路径的撕裂原字节已在独立区冻结）；延迟样本只进进程内窗口。
        self.rejects.add(
            control_id,
            "utf8_mid_break",
            detail,
            charset_code=verdict.code,
            byte_size=len(frame.payload),
        )
        # 延迟按「整次拒收」计，含落拒收廊的写库耗时，报给预算核验。
        report.reject_latency_ms = round((time.perf_counter() - started) * 1000.0, 3)
        self.queue.record_reject(report.reject_latency_ms)
        return report

    @staticmethod
    def _control_id_for_frame(frame: MllpFrame, hint: str | None) -> str:
        """从原始字节尽力取 MSH-10；取不到则用长度指纹，绝不解码撕裂字段。"""
        if hint:
            try:
                msg = scan_message(hint)
                cid = msg.control_id()
                if cid:
                    return cid
            except Hl7ScanError:
                pass
        head = frame.payload[:4096].decode("latin-1")
        for line in head.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            if line.startswith("MSH") and len(line) > 3:
                sep = line[3]
                fields = line.split(sep)
                if len(fields) > 9 and fields[9]:
                    return fields[9]
        return f"torn-{len(frame.payload)}"

    @staticmethod
    def _apply_verdict(report: IngestReport, verdict: CharsetVerdict) -> None:
        report.charset_code = verdict.code
        report.charset_ok = verdict.ok
        report.charset_green = verdict.green
        report.char_count = verdict.char_count
        report.torn_bytes = verdict.torn_bytes
        report.expected_bytes = verdict.expected_bytes
        report.error_offset = verdict.error_offset
        if not verdict.green:
            report.issues.append(verdict.code)

    # ------------------------------------------------------------------ ACK 预检
    def ingest_ack_only(self, text: str) -> IngestReport:
        report = IngestReport(policy=self.policy)
        try:
            msg = scan_message(text)
        except Hl7ScanError as err:
            report.issues.append(str(err))
            return report
        msa = msg.segment("MSA")
        if msa is None:
            report.issues.append("ack_without_msa")
        else:
            code = msa.fields[1] if len(msa.fields) > 1 else ""
            report.issues.extend(validate_ack_code(code))
        control_id = msg.control_id()
        report.control_id = control_id
        parent = self.book.by_control(control_id)
        if parent is None:
            report.issues.append("ack_without_msg")
        return report

    def wrap_preview(self, text: str) -> dict:
        try:
            raw = wrap_hl7_body(text)
        except MllpFrameError as err:
            return {"ok": False, "error": str(err)}
        frame, rest, warnings = unwrap_lenient(raw)
        verdict = inspect_payload(frame.payload) if frame else None
        return {
            "ok": True,
            "byte_length": len(raw),
            "warnings": warnings,
            "rest_length": len(rest),
            "frame_bytes": len(frame.payload) if frame else 0,
            "charset": verdict.as_dict() if verdict else None,
        }

    # ------------------------------------------------------------------ 乙路径补正
    def correct_quarantine(self, quarantine_id: int, corrected_text: str) -> dict:
        """乙路径：值班补正 → 字符集与段校验全绿 → 新修订版本正式落册，原乱码版本冻结。"""
        if self.policy != "quarantine":
            return {"ok": False, "error": "本机口径为甲路径硬拒，不接受撕裂冻结补正"}
        row = self.quarantine.get_bytes(quarantine_id)
        if row is None:
            return {"ok": False, "error": "冻结记录不存在"}
        if row["state"] != "frozen":
            return {"ok": False, "error": f"冻结记录状态为 {row['state']}，不可补正"}

        declared = extract_declared_charset(corrected_text.encode("utf-8"))
        verdict = inspect_text(corrected_text, declared_charset=declared)
        if not verdict.green:
            return {
                "ok": False,
                "error": "补正文本字符集未齐套",
                "charset": verdict.as_dict(),
            }

        try:
            msg = scan_message(corrected_text)
        except Hl7ScanError as err:
            return {"ok": False, "error": f"补正消息段校验失败：{err}", "charset": verdict.as_dict()}

        issues: list[str] = []
        issues.extend(msg.issues)
        issues.extend(validate_structure(msg))
        issues.extend(validate_version(msg))
        issues.extend(validate_pid_registered(msg, self.patients.all_ids()))
        issues.extend(validate_obr_chain(msg))
        if issues:
            return {
                "ok": False,
                "error": "补正消息段校验未全绿，拒绝落册",
                "issues": issues,
                "charset": verdict.as_dict(),
            }

        control_id = msg.control_id() or str(row["control_id"])
        decision = self.router.decide(msg, source_facility="LAB")
        if not decision.accepted or decision.issues:
            return {
                "ok": False,
                "error": "补正消息路由未通过",
                "issues": decision.issues,
                "charset": verdict.as_dict(),
            }

        control_id = msg.control_id() or str(row["control_id"])
        # 新版本号至少为「冻结版本 + 1」；实际写入时 INSERT 会再取 MAX(revision)+1
        # 作为下限，保证并发下不重复。
        revision_floor = int(row.get("version", 1)) + 1
        message_id = self.book.record_inbound(
            control_id=control_id,
            message_type=msg.message_type(),
            payload_text=corrected_text,
            route_profile=decision.profile_code,
            status=LANDED,
            issues_json="[]",
            charset_code=verdict.code,
            charset_ok=verdict.ok,
            char_count=verdict.char_count,
            revision=revision_floor,
            parent_id=None,
        )
        landed = self.book.messages.by_control_id(control_id)
        revision = int(landed["revision"]) if landed else revision_floor
        self.quarantine.set_state(quarantine_id, "frozen_corrected")
        return {
            "ok": True,
            "message_id": message_id,
            "control_id": control_id,
            "revision": revision,
            "charset": verdict.as_dict(),
            "quarantine_id": quarantine_id,
            "quarantine_state": "frozen_corrected",
        }
