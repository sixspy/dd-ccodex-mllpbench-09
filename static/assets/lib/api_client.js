(function () {
  const state = { token: localStorage.getItem("mllpbench_token") || "" };

  async function request(path, options) {
    const opts = options || {};
    const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    if (state.token) {
      headers.Authorization = "Bearer " + state.token;
    }
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    if (res.status === 401) {
      state.token = "";
      localStorage.removeItem("mllpbench_token");
    }
    const data = await res.json().catch(function () {
      return {};
    });
    return { status: res.status, data: data };
  }

  window.MllpApi = {
    getToken: function () {
      return state.token;
    },
    setToken: function (token) {
      state.token = token || "";
      if (state.token) {
        localStorage.setItem("mllpbench_token", state.token);
      }
    },
  login: function (login, password) {
      return request("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ login: login, password: password }),
      });
    },
    me: function () {
      return request("/api/auth/me");
    },
    segCatalog: function () {
      return request("/api/seg_catalog");
    },
    messages: function (status) {
      const q = status ? "?status=" + encodeURIComponent(status) : "";
      return request("/api/messages" + q);
    },
    rejects: function () {
      return request("/api/rejects");
    },
    charsetStatus: function () {
      return request("/api/charset/status");
    },
    policy: function () {
      return request("/api/policy");
    },
    quarantine: function () {
      return request("/api/quarantine");
    },
    quarantinePayload: function (id) {
      return request("/api/quarantine/" + id + "/payload");
    },
    correctQuarantine: function (id, correctedText) {
      return request("/api/quarantine/" + id + "/correct", {
        method: "POST",
        body: JSON.stringify({ corrected_text: correctedText }),
      });
    },
    probeCharset: function (b64) {
      return request("/api/charset/probe", {
        method: "POST",
        body: JSON.stringify({ b64: b64 }),
      });
    },
    queueStats: function () {
      return request("/api/queue/stats");
    },
    ingestText: function (text, facility) {
      return request("/api/ingest/text", {
        method: "POST",
        body: JSON.stringify({ text: text, source_facility: facility || "LAB" }),
      });
    },
    ingestSample: function () {
      return request("/api/ingest/sample_oru", { method: "POST", body: "{}" });
    },
    ingestBytes: function (b64, facility) {
      return request("/api/ingest/bytes", {
        method: "POST",
        body: JSON.stringify({ b64: b64, source_facility: facility || "LAB" }),
      });
    },
    archive: function () {
      return request("/api/archive");
    },
    routerProfiles: function () {
      return request("/api/router/profiles");
    },
  };
})();