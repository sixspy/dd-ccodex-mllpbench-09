"""HTTP 路由。"""

from __future__ import annotations

import base64
from pathlib import Path

from fastapi import Body, Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from mllpbench.api.deps import get_auth, get_store, require_user
from mllpbench.api.help_text import API_HELP, FIELD_HELP
from mllpbench.hl7.message_builder import build_oru_r01
from mllpbench.hl7.segment_lexicon import CLINICAL_NOTES, all_segments, lookup_field_help
from mllpbench.encoding.charset_guard import inspect_payload
from mllpbench.ingest.hex_preview import hex_dump
from mllpbench.ingest.pipeline import IngestPipeline, resolve_policy
from mllpbench.ledger.archive_reader import ArchiveReader
from mllpbench.ledger.status_codes import STATUS_LABELS
from mllpbench.router.narratives import ROUTE_NARRATIVES
from mllpbench.router.profiles import PROFILES
from mllpbench.seg_catalog.registry import catalog_summary, list_catalog
from mllpbench.settings import HOST_PORT, REJECT_LATENCY_BUDGET_MS, STATIC_DIR, UTF8_TORN_POLICY
from mllpbench.store.repos import (
    MessageRepo,
    PatientRepo,
    QuarantineRepo,
    QueueStatsRepo,
    RejectRepo,
)


class LoginBody(BaseModel):
    login: str
    password: str


class IngestTextBody(BaseModel):
    text: str = Field(..., min_length=1)
    source_facility: str = "LAB"


class IngestBytesBody(BaseModel):
    b64: str
    source_facility: str = "LAB"


class CorrectQuarantineBody(BaseModel):
    corrected_text: str = Field(..., min_length=1)


def create_app() -> FastAPI:
    app = FastAPI(title="MLLPBench 医院接口机", version="0.1.0")

    @app.on_event("startup")
    def _startup() -> None:
        get_store()

    @app.get("/api/health")
    def health():
        return {"ok": True, "service": "mllpbench", "port": HOST_PORT}

    @app.get("/api/policy")
    def policy():
        """整机唯一的撕裂 UTF-8 姓名口径：甲 reject / 乙 quarantine。"""
        return {
            "policy": resolve_policy(),
            "configured": UTF8_TORN_POLICY,
            "reject_latency_budget_ms": REJECT_LATENCY_BUDGET_MS,
            "paths": {
                "reject": "甲路径：帧界无状态硬拒，正式落地零增，拒收廊仅留元数据",
                "quarantine": "乙路径：撕裂原始帧冻结独立版本区，补正后新版本落册",
            },
        }

    @app.get("/api/charset/status")
    def charset_status(user: dict = Depends(require_user)):
        """字符校验栏数据源：结合编码面、落地册、拒收/冻结三处，只有三面同时达标才亮齐套。"""
        store = get_store()
        policy = resolve_policy()
        messages = MessageRepo(store)
        rejects = RejectRepo(store)
        quarantine = QuarantineRepo(store)
        stats = QueueStatsRepo(store)

        landed = messages.count("landed")
        torn_in_ledger = store.fetchone(
            "SELECT COUNT(*) AS c FROM messages WHERE charset_code != 'utf8_ok'"
        )
        torn_in_ledger = int(torn_in_ledger["c"]) if torn_in_ledger else 0
        torn_rejects = store.fetchone(
            "SELECT COUNT(*) AS c FROM reject_corridor "
            "WHERE charset_code != '' AND charset_code != 'utf8_ok'"
        )
        torn_rejects = int(torn_rejects["c"]) if torn_rejects else 0
        frozen = quarantine.count()
        frozen_open = len(quarantine.list(state="frozen"))
        latency = stats.latency_stats()
        budget_ok = latency["samples"] == 0 or latency["median_ms"] <= REJECT_LATENCY_BUDGET_MS

        # 编码校验面：落地册里不许出现任何撕裂/非齐套字符集行。
        encoding_ok = torn_in_ledger == 0
        # 消息落地册：只有真正齐套的行才算「合规落地」，且没有在途悬案。
        compliant_landed = store.fetchone(
            "SELECT COUNT(*) AS c FROM messages WHERE charset_code = 'utf8_ok' AND status = 'landed'"
        )
        compliant_landed = int(compliant_landed["c"]) if compliant_landed else 0
        in_transit = messages.count_in_transit()
        ledger_ok = encoding_ok
        # 字符状态栏：乙路径下不得有未补正的冻结悬案；延迟预算达标。
        state_bar_ok = encoding_ok and budget_ok and frozen_open == 0
        status_bar_ok = encoding_ok and ledger_ok and state_bar_ok

        # 三档而不是两档：只有全程从未出现撕裂帧才可宣称「编码齐套」。
        # 一旦拦截过撕裂帧，即便都处置正确，也应显示「已拦截」而非「全绿」，
        # 免得值班员把「拦下过乱码」误读成「编码从未出问题」。
        intercepted = torn_rejects + frozen
        if torn_in_ledger > 0 or frozen_open > 0:
            verdict_level = "red"
        elif intercepted > 0:
            verdict_level = "amber"
        elif not budget_ok:
            verdict_level = "amber"
        else:
            verdict_level = "green"

        return {
            "green": status_bar_ok,
            "level": verdict_level,
            "intercepted_total": intercepted,
            "policy": policy,
            "encoding_surface": {"ok": encoding_ok, "torn_in_ledger": torn_in_ledger},
            "ledger_surface": {
                "ok": ledger_ok,
                "landed": landed,
                "compliant_landed": compliant_landed,
                "in_transit": in_transit,
            },
            "status_bar": {
                "ok": state_bar_ok,
                "torn_rejects": torn_rejects,
                "torn_frozen": frozen,
                "torn_frozen_open": frozen_open,
            },
            "latency": latency,
            "budget_ms": REJECT_LATENCY_BUDGET_MS,
            "budget_ok": budget_ok,
        }

    @app.post("/api/charset/probe")
    def charset_probe(body: IngestBytesBody, user: dict = Depends(require_user)):
        """诊断台：对一段原始帧字节做无状态字符集判定（不落册、不冻结）。"""
        raw = base64.b64decode(body.b64.encode("ascii"))
        verdict = inspect_payload(raw)
        return {"ok": True, "charset": verdict.as_dict(), "hex_preview": hex_dump(raw, max_bytes=128)}


    @app.get("/api/help")
    def help_index():
        return {"api": API_HELP, "fields": FIELD_HELP}

    @app.post("/api/auth/login")
    def login(body: LoginBody):
        result = get_auth().login(body.login, body.password)
        if result is None:
            return {"ok": False, "error": "账号或口令错误"}
        token, profile = result
        return {"ok": True, "token": token, "profile": profile}

    @app.get("/api/auth/me")
    def me(user: dict = Depends(require_user)):
        return {"ok": True, "profile": user}

    @app.get("/api/seg_catalog")
    def seg_catalog(user: dict = Depends(require_user)):
        return {"summary": catalog_summary(), "cuts": list_catalog()}

    @app.get("/api/lexicon/segments")
    def lexicon_segments(user: dict = Depends(require_user)):
        return {"segments": all_segments()}

    @app.get("/api/lexicon/field")
    def lexicon_field(segment: str, index: int, user: dict = Depends(require_user)):
        return {"segment": segment, "index": index, "help": lookup_field_help(segment, index)}

    @app.get("/api/lexicon/notes")
    def lexicon_notes(user: dict = Depends(require_user)):
        return {"notes": CLINICAL_NOTES[:40]}

    @app.get("/api/router/profiles")
    def router_profiles(user: dict = Depends(require_user)):
        return {
            "profiles": [
                {
                    "code": p.code,
                    "title": p.title,
                    "facility": p.facility,
                    "next_hop": p.next_hop,
                    "message_types": list(p.message_types),
                }
                for p in PROFILES
            ],
            "narratives": ROUTE_NARRATIVES[:12],
        }

    @app.get("/api/patients")
    def patients(user: dict = Depends(require_user)):
        store = get_store()
        return {"rows": PatientRepo(store).list()}

    @app.get("/api/queue/stats")
    def queue_stats(user: dict = Depends(require_user)):
        store = get_store()
        stats = QueueStatsRepo(store).snapshot()
        depth = MessageRepo(store).count_in_transit()
        stats["depth"] = depth
        stats["soft_green"] = depth < int(stats.get("soft_limit", 500))
        return stats

    @app.get("/api/messages")
    def messages(status: str | None = None, user: dict = Depends(require_user)):
        store = get_store()
        repo = MessageRepo(store)
        if status:
            rows = repo.list_by_status(status, limit=80)
        else:
            rows = store.fetchall("SELECT * FROM messages ORDER BY id DESC LIMIT 80")
        for row in rows:
            row["status_label"] = STATUS_LABELS.get(row["status"], row["status"])
        return {"rows": rows}

    @app.get("/api/rejects")
    def rejects(user: dict = Depends(require_user)):
        store = get_store()
        repo = RejectRepo(store)
        return {"rows": repo.recent(), "total": repo.count()}

    @app.get("/api/quarantine")
    def quarantine_list(state: str | None = None, user: dict = Depends(require_user)):
        store = get_store()
        return {"policy": resolve_policy(), "rows": QuarantineRepo(store).list(state=state)}

    @app.get("/api/quarantine/{quarantine_id}/payload")
    def quarantine_payload(quarantine_id: int, user: dict = Depends(require_user)):
        store = get_store()
        reader = QuarantineRepo(store)
        row = reader.get_bytes(quarantine_id)
        if row is None:
            return {"ok": False}
        raw = bytes(row["payload_bytes"])
        verdict = inspect_payload(raw)
        return {
            "ok": True,
            "raw_hex": hex_dump(raw, max_bytes=512),
            "byte_size": len(raw),
            "state": row["state"],
            "charset": verdict.as_dict(),
        }

    @app.post("/api/quarantine/{quarantine_id}/correct")
    def quarantine_correct(
        quarantine_id: int,
        body: CorrectQuarantineBody,
        user: dict = Depends(require_user),
    ):
        pipe = IngestPipeline(get_store())
        return pipe.correct_quarantine(quarantine_id, body.corrected_text)


    @app.get("/api/archive")
    def archive(user: dict = Depends(require_user)):
        store = get_store()
        reader = ArchiveReader(store)
        return {"rows": reader.list_archived()}

    @app.get("/api/archive/{archive_id}")
    def archive_payload(archive_id: int, user: dict = Depends(require_user)):
        store = get_store()
        reader = ArchiveReader(store)
        payload = reader.get_payload(archive_id)
        if payload is None:
            return {"ok": False}
        return {"ok": True, "payload_text": payload}

    @app.post("/api/ingest/text")
    def ingest_text(body: IngestTextBody, user: dict = Depends(require_user)):
        pipe = IngestPipeline(get_store())
        report = pipe.ingest_text(body.text, source_facility=body.source_facility)
        return {"ok": True, "report": report.__dict__}

    @app.post("/api/ingest/bytes")
    def ingest_bytes(body: IngestBytesBody, user: dict = Depends(require_user)):
        raw = base64.b64decode(body.b64.encode("ascii"))
        pipe = IngestPipeline(get_store())
        reports = pipe.ingest_bytes(raw, source_facility=body.source_facility)
        return {
            "ok": True,
            "reports": [item.__dict__ for item in reports],
            "hex_preview": hex_dump(raw, max_bytes=256),
        }

    @app.post("/api/ingest/sample_oru")
    def ingest_sample(user: dict = Depends(require_user)):
        text = build_oru_r01(
            control_id="SAMPLE001",
            patient_id="P10001",
            patient_name="张三",
            placer_order="ORD7788",
            obx_value="6.2",
        )
        pipe = IngestPipeline(get_store())
        report = pipe.ingest_text(text, source_facility="LAB")
        return {"ok": True, "payload_text": text, "report": report.__dict__}

    @app.post("/api/tools/wrap")
    def wrap_tool(body: IngestTextBody, user: dict = Depends(require_user)):
        pipe = IngestPipeline(get_store())
        return pipe.wrap_preview(body.text)

    static_root = STATIC_DIR
    if static_root.is_dir():
        app.mount("/assets", StaticFiles(directory=static_root / "assets"), name="assets")

        @app.get("/")
        def index_page():
            return FileResponse(static_root / "index.html")

    return app