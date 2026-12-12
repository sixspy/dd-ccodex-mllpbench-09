(function () {
  window.LedgerDeckView = {
    props: ["refreshTick"],
    data: function () {
      return { rows: [], filter: "", loading: false };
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
        this.loading = true;
        const res = await window.MllpApi.messages();
        this.loading = false;
        if (res.status === 200) {
          this.rows = res.data.rows || [];
        }
      },
      filteredRows: function () {
        const q = this.filter.trim().toLowerCase();
        if (!q) {
          return this.rows;
        }
        return this.rows.filter(function (row) {
          return (
            String(row.control_id).toLowerCase().includes(q) ||
            String(row.message_type).toLowerCase().includes(q)
          );
        });
      },
    },
    template: `
    <section class="panel ledger-deck">
      <header>
        <h2>落地册甲板</h2>
        <input v-model="filter" placeholder="按控制号或消息类型筛选" />
      </header>
      <table>
        <thead>
          <tr><th>ID</th><th>控制号</th><th>类型</th><th>状态</th><th>编码</th><th>字符数</th><th>版本</th><th>路由</th><th>字节</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in filteredRows()" :key="row.id">
            <td>{{ row.id }}</td>
            <td>{{ row.control_id }}</td>
            <td>{{ row.message_type }}</td>
            <td><span class="pill">{{ row.status_label || row.status }}</span></td>
            <td>
              <span
                class="pill"
                :class="row.charset_code === 'utf8_ok' ? 'ok' : 'bad'"
              >{{ row.charset_code === 'utf8_ok' ? '齐套' : '撕裂' }}</span>
            </td>
            <td>{{ row.char_count == null ? '—' : row.char_count }}</td>
            <td>v{{ row.revision || 1 }}</td>
            <td>{{ row.route_profile }}</td>
            <td>{{ row.byte_size }}</td>
          </tr>
        </tbody>
      </table>
      <p v-if="loading" class="muted">加载中…</p>
    </section>
    `,
  };
})();