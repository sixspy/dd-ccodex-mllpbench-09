(function () {
  window.InboundHallView = {
    props: ["tokenReady"],
    emits: ["ingested"],
    data: function () {
      return {
        payload: "",
        facility: "LAB",
        busy: false,
        lastReport: null,
        hexPreview: "",
        queue: null,
        policy: "",
        b64: "",
        b64Busy: false,
        b64Reports: [],
      };
    },
    mounted: function () {
      this.refreshQueue();
      this.loadPolicy();
    },
    methods: {
      loadPolicy: async function () {
        const res = await window.MllpApi.policy();
        if (res.status === 200) {
          this.policy = res.data.policy;
        }
      },
      refreshQueue: async function () {
        const res = await window.MllpApi.queueStats();
        if (res.status === 200) {
          this.queue = res.data;
        }
      },
      submit: async function () {
        if (!this.payload.trim()) {
          return;
        }
        this.busy = true;
        const res = await window.MllpApi.ingestText(this.payload, this.facility);
        this.busy = false;
        if (res.status === 200 && res.data.report) {
          this.lastReport = res.data.report;
          this.$emit("ingested");
          this.refreshQueue();
        }
      },
      submitBytes: async function () {
        if (!this.b64.trim()) {
          return;
        }
        this.b64Busy = true;
        const res = await window.MllpApi.ingestBytes(this.b64.trim(), this.facility);
        this.b64Busy = false;
        if (res.status === 200) {
          this.b64Reports = res.data.reports || [];
          this.hexPreview = res.data.hex_preview || "";
          this.$emit("ingested");
          this.refreshQueue();
        }
      },
      loadSample: async function () {
        this.busy = true;
        const res = await window.MllpApi.ingestSample();
        this.busy = false;
        if (res.data && res.data.payload_text) {
          this.payload = res.data.payload_text;
          this.lastReport = res.data.report;
          this.$emit("ingested");
          this.refreshQueue();
        }
      },
      charsetClass: function (report) {
        if (!report) {
          return "";
        }
        return report.charset_green ? "seg-ok" : "seg-bad";
      },
      charsetLabel: function (report) {
        if (!report || !report.charset_code) {
          return "—";
        }
        if (report.charset_green) {
          return "编码齐套";
        }
        return "编码撕裂（" + report.charset_code + "）";
      },
    },
    template: `
    <section class="panel inbound-hall">
      <header>
        <h2>入站大厅</h2>
        <p class="muted">粘贴 HL7 文本或 MLLP 原始帧字节，经字符集守卫后再落册。</p>
        <p class="muted" v-if="policy">当前口径：{{ policy === 'quarantine' ? '乙路径 · 冻结补正' : '甲路径 · 无状态硬拒' }}</p>
      </header>
      <div class="queue-banner" v-if="queue">
        在途深度：{{ queue.depth }}
        <span :class="queue.soft_green ? 'pill ok' : 'pill warn'">软阈 {{ queue.soft_limit }}</span>
        <span class="muted"> · 累计拒收 {{ queue.rejected_total || 0 }}</span>
      </div>
      <label>发送设施</label>
      <select v-model="facility">
        <option value="LAB">检验 LAB</option>
        <option value="REG">挂号 REG</option>
        <option value="RIS">放射 RIS</option>
      </select>
      <label>HL7 载荷（文本）</label>
      <textarea v-model="payload" rows="10" placeholder="MSH|..."></textarea>
      <div class="actions">
        <button :disabled="busy" @click="submit">提交入站</button>
        <button class="secondary" :disabled="busy" @click="loadSample">注入样本 ORU</button>
      </div>
      <label>MLLP 原始帧（Base64，含撕裂多字节样本时走此路）</label>
      <textarea v-model="b64" rows="5" placeholder="0x0B…0x1C0x0D 的 Base64"></textarea>
      <div class="actions">
        <button :disabled="b64Busy" @click="submitBytes">提交原始字节</button>
      </div>
      <div v-if="lastReport" class="report-box">
        <h3>最近报告</h3>
        <p>控制号：{{ lastReport.control_id }}</p>
        <p>状态：{{ lastReport.status }}</p>
        <p :class="charsetClass(lastReport)">字符校验：{{ charsetLabel(lastReport) }}</p>
        <p>问题：{{ $root.fmtIssues(lastReport.issues) }}</p>
      </div>
      <div v-if="b64Reports.length" class="report-box">
        <h3>原始字节报告</h3>
        <div v-for="(rep, idx) in b64Reports" :key="idx" class="byte-report">
          <p>控制号：{{ rep.control_id || '（无）' }} · 状态：{{ rep.status }}</p>
          <p :class="charsetClass(rep)">字符校验：{{ charsetLabel(rep) }}
            <span v-if="!rep.charset_green && rep.torn_bytes">
              （撕裂 {{ rep.torn_bytes }}/{{ rep.expected_bytes }} 字节，偏移 {{ rep.error_offset }}）
            </span>
          </p>
        </div>
        <pre class="hex" v-if="hexPreview">{{ hexPreview }}</pre>
      </div>
    </section>
    `,
  };
})();
