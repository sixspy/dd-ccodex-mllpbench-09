(function () {
  window.RejectGalleryView = {
    props: ["refreshTick"],
    emits: ["ingested"],
    data: function () {
      return {
        rows: [],
        archive: [],
        policy: "",
        quarantine: [],
        selected: null,
        selectedHex: "",
        correctText: "",
        correctResult: null,
        busy: false,
      };
    },
    watch: {
      refreshTick: function () {
        this.load();
      },
    },
    mounted: function () {
      this.load();
    },
    methods: {
      load: async function () {
        const rej = await window.MllpApi.rejects();
        if (rej.status === 200) {
          this.rows = rej.data.rows || [];
        }
        const arc = await window.MllpApi.archive();
        if (arc.status === 200) {
          this.archive = arc.data.rows || [];
        }
        const q = await window.MllpApi.quarantine();
        if (q.status === 200) {
          this.policy = q.data.policy || "";
          this.quarantine = q.data.rows || [];
        }
      },
      reasonDetail: function (row) {
        if (row.charset_code === "utf8_mid_break") {
          return "多字节撕裂 · 已硬拒";
        }
        return row.reason;
      },
      openFrozen: async function (row) {
        this.selected = row;
        this.correctText = "";
        this.correctResult = null;
        const res = await window.MllpApi.quarantinePayload(row.id);
        if (res.status === 200 && res.data.ok) {
          this.selectedHex = res.data.raw_hex;
        }
      },
      submitCorrection: async function () {
        if (!this.selected || !this.correctText.trim()) {
          return;
        }
        this.busy = true;
        const res = await window.MllpApi.correctQuarantine(this.selected.id, this.correctText);
        this.busy = false;
        this.correctResult = res.data;
        if (res.data && res.data.ok) {
          this.$emit("ingested");
          this.load();
        }
      },
    },
    template: `
    <section class="panel reject-gallery">
      <header>
        <h2>拒收廊与归档旁路</h2>
        <p class="muted">在途与归档分栏展示，避免 archive_mix 混读。</p>
        <p class="muted" v-if="policy">整机口径：{{ policy === 'quarantine' ? '乙路径 · 冻结补正' : '甲路径 · 无状态硬拒' }}</p>
      </header>
      <div class="split">
        <div>
          <h3>拒收廊</h3>
          <ul class="timeline">
            <li v-for="row in rows" :key="row.id" :class="{'danger-line': row.charset_code === 'utf8_mid_break'}">
              <strong>{{ row.control_id || '（无控制号）' }}</strong>
              <span class="pill warn" v-if="row.charset_code === 'utf8_mid_break'">编码撕裂</span>
              <span>{{ reasonDetail(row) }}</span>
              <small>{{ row.created_at }} · 字节 {{ row.byte_size || 0 }}</small>
            </li>
          </ul>
          <p v-if="!rows.length" class="muted">拒收廊为空</p>
        </div>
        <div>
          <h3>只读归档</h3>
          <ul class="timeline muted-archive">
            <li v-for="row in archive" :key="row.id">
              {{ row.control_id }} · {{ row.message_type }}
              <small>{{ row.archived_at }}</small>
            </li>
          </ul>
        </div>
      </div>

      <div class="quarantine-zone" v-if="policy === 'quarantine'">
        <h3>撕裂冻结区（乙路径）</h3>
        <p class="muted">原始撕裂帧按字节冻结，绝不与正式落地册同表；补正全绿后以新版本落册，原乱码版本冻结。</p>
        <ul class="timeline">
          <li v-for="row in quarantine" :key="row.id">
            <strong>{{ row.control_id }}</strong>
            <span class="pill stub">{{ row.state }}</span>
            <span>v{{ row.version }} · {{ row.charset_code }} · 字节 {{ row.byte_size }}</span>
            <small>{{ row.created_at }}</small>
            <button class="link" @click="openFrozen(row)">查看冻结原字节并补正</button>
          </li>
        </ul>
        <p v-if="!quarantine.length" class="muted">冻结区为空</p>

        <div v-if="selected" class="frozen-detail">
          <h4>冻结记录 #{{ selected.id }} · {{ selected.control_id }}</h4>
          <pre class="hex">{{ selectedHex }}</pre>
          <label>补正后的合规 HL7 文本（须字符集齐套且段校验全绿）</label>
          <textarea v-model="correctText" rows="8" placeholder="MSH|..."></textarea>
          <div class="actions">
            <button :disabled="busy" @click="submitCorrection">提交补正并复验</button>
          </div>
          <div v-if="correctResult" class="report-box">
            <p v-if="correctResult.ok">复验全绿：新版本 v{{ correctResult.revision }} 已正式落册（消息 #{{ correctResult.message_id }}），原乱码版本冻结。</p>
            <p v-else class="error">复验未通过：{{ correctResult.error }}</p>
          </div>
        </div>
      </div>
    </section>
    `,
  };
})();
