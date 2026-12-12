(function () {
  window.SegCatalogTreeView = {
    data: function () {
      return { summary: null, cuts: [], profiles: [] };
    },
    mounted: function () {
      this.load();
    },
    methods: {
      load: async function () {
        const cat = await window.MllpApi.segCatalog();
        if (cat.status === 200) {
          this.summary = cat.data.summary;
          this.cuts = cat.data.cuts || [];
        }
        const prof = await window.MllpApi.routerProfiles();
        if (prof.status === 200) {
          this.profiles = prof.data.profiles || [];
        }
      },
      grouped: function () {
        const map = {};
        this.cuts.forEach(function (cut) {
          const key = cut.seg_type || cut.seg_type_dir;
          if (!map[key]) {
            map[key] = [];
          }
          map[key].push(cut);
        });
        return map;
      },
    },
    template: `
    <section class="panel seg-catalog">
      <header>
        <h2>段型目录</h2>
        <p v-if="summary" class="muted">
          共 {{ summary.total }} 切口，已接线 {{ summary.wired }}，空桩 {{ summary.stubs }}
        </p>
      </header>
      <div class="seg-grid">
        <div v-for="(items, seg) in grouped()" :key="seg" class="seg-card">
          <h3>{{ seg }}</h3>
          <ul>
            <li v-for="cut in items" :key="cut.slug">
              <span class="slug">{{ cut.slug }}</span>
              <span>{{ cut.title }}</span>
              <span class="pill stub" v-if="!cut.wired">空桩</span>
            </li>
          </ul>
        </div>
      </div>
      <h3>路由档案</h3>
      <ul class="profile-list">
        <li v-for="p in profiles" :key="p.code">{{ p.title }} → {{ p.next_hop }}</li>
      </ul>
    </section>
    `,
  };
})();