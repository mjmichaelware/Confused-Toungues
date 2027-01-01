function markHebrew(text) {
  return text.replace(/[\u0590-\u05FF]+/g, function (run) {
    return '<bdi lang="he" dir="rtl">' + run + "</bdi>";
  });
}

if (typeof module !== "undefined") module.exports = { markHebrew };
