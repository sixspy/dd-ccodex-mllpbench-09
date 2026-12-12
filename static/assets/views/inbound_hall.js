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
      };
    },
    mounted: function () {
      this.refreshQueue();
    },
    methods: {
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
    },
    template: `
    <section class="panel inbound-hall">
      <header>
        <h2>入站大厅</h2>
        <p class="muted">粘贴 HL7 文本或加载样本 ORU，经 MLLP 逻辑落册。</p>
      </header>
      <div class="queue-banner" v-if="queue">
        在途深度：{{ queue.depth }}
        <span :class="queue.soft_green ? 'pill ok' : 'pill warn'">软阈 {{ queue.soft_limit }}</span>
      </div>
      <label>发送设施</label>
      <select v-model="facility">
        <option value="LAB">检验 LAB</option>
        <option value="REG">挂号 REG</option>
        <option value="RIS">放射 RIS</option>
      </select>
      <label>HL7 载荷</label>
      <textarea v-model="payload" rows="12" placeholder="MSH|..."></textarea>
      <div class="actions">
        <button :disabled="busy" @click="submit">提交入站</button>
        <button class="secondary" :disabled="busy" @click="loadSample">注入样本 ORU</button>
      </div>
      <div v-if="lastReport" class="report-box">
        <h3>最近报告</h3>
        <p>控制号：{{ lastReport.control_id }}</p>
        <p>状态：{{ lastReport.status }}</p>
        <p>问题：{{ $root.fmtIssues(lastReport.issues) }}</p>
      </div>
    </section>
    `,
  };
})();