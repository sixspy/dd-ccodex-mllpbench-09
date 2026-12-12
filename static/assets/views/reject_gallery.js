(function () {
  window.RejectGalleryView = {
    props: ["refreshTick"],
    data: function () {
      return { rows: [], archive: [] };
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
      },
    },
    template: `
    <section class="panel reject-gallery">
      <header>
        <h2>拒收廊与归档旁路</h2>
        <p class="muted">在途与归档分栏展示，避免 archive_mix 混读。</p>
      </header>
      <div class="split">
        <div>
          <h3>拒收廊</h3>
          <ul class="timeline">
            <li v-for="row in rows" :key="row.id">
              <strong>{{ row.control_id || '（无控制号）' }}</strong>
              <span>{{ row.reason }}</span>
              <small>{{ row.created_at }}</small>
            </li>
          </ul>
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
    </section>
    `,
  };
})();