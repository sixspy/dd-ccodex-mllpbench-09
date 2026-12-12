(function () {
  function highlightSegments(text) {
    return text
      .split(/\r\n|\n|\r/)
      .map(function (line) {
        if (!line) {
          return "";
        }
        const name = line.slice(0, 3);
        return "<span class='seg-name'>" + name + "</span>" + line.slice(3);
      })
      .join("<br/>");
  }

  function statusBadge(status) {
    const map = {
      in_transit: "在途",
      landed: "已落地",
      rejected: "拒收",
      batch_pending: "批暂存",
    };
    return map[status] || status;
  }

  const TOOLTIPS = [];
  for (let i = 0; i < 35; i += 1) {
    TOOLTIPS.push("段型目录切口 #" + (i + 1) + "：畸形字节须先截断再展示。");
  }

  window.MllpFmt = {
    highlightSegments: highlightSegments,
    statusBadge: statusBadge,
    tooltips: TOOLTIPS,
    formatIssues: function (issues) {
      if (!issues || !issues.length) {
        return "无";
      }
      return issues.join("；");
    },
  };
})();