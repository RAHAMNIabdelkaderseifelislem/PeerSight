/* PeerSight local web app (v1.1). Plain JavaScript, no dependencies.
 * All review text is inserted with textContent, never as HTML. */
(function () {
  "use strict";

  var app = document.getElementById("app");
  var status = null;      // from /api/status
  var pollTimer = null;   // refreshes a running review
  var STATUS_LABELS = { queued: "Queued", running: "Running", done: "Done", failed: "Failed" };

  // ---------- helpers ----------

  function el(tag, props) {
    var node = document.createElement(tag);
    var children = Array.prototype.slice.call(arguments, 2);
    Object.keys(props || {}).forEach(function (key) {
      var value = props[key];
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.indexOf("on") === 0) node.addEventListener(key.slice(2), value);
      else if (value === true) node.setAttribute(key, "");
      else if (value !== false && value !== null && value !== undefined) node.setAttribute(key, value);
    });
    children.forEach(function (child) {
      if (child === null || child === undefined || child === false) return;
      if (Array.isArray(child)) child.forEach(function (c) { node.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
      else node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    });
    return node;
  }

  function clear() {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    app.textContent = "";
  }

  function show(node) { clear(); app.appendChild(node); }

  function setNav(name) {
    document.querySelectorAll("[data-nav]").forEach(function (a) {
      a.classList.toggle("active", a.getAttribute("data-nav") === name);
    });
  }

  function api(method, path, body) {
    var opts = { method: method, headers: {} };
    if (body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    return fetch(path, opts).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (data) {
        return { ok: res.ok, status: res.status, data: data };
      });
    });
  }

  function readAsBase64(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () {
        var s = String(reader.result);
        resolve(s.slice(s.indexOf(",") + 1));
      };
      reader.onerror = function () { reject(reader.error); };
      reader.readAsDataURL(file);
    });
  }

  function formatTime(ts) {
    if (!ts) return "";
    var d = new Date(ts * 1000);
    return d.toLocaleString();
  }

  function recBadge(text) {
    var t = String(text || "");
    var cls = "warn";
    if (/reject/i.test(t)) cls = "bad";
    else if (/accept/i.test(t)) cls = "ok";
    return el("span", { class: "badge " + cls, text: t || "No recommendation" });
  }

  function statusBadge(s) {
    var cls = { queued: "muted", running: "", done: "ok", failed: "bad" }[s] || "muted";
    return el("span", { class: "badge " + cls, text: STATUS_LABELS[s] || s });
  }

  function providerNotice(name) {
    if (!status) return null;
    if (status.local_providers.indexOf(name) >= 0) return null;
    return el("div", { class: "notice cloud", text: "The provider \u201c" + name + "\u201d is a cloud service. The paper text is sent to it." });
  }

  function pre(text) { return el("pre", { class: "raw", text: text || "" }); }

  function kv(label, value) {
    return el("div", { class: "meta" }, el("strong", { text: label + ":" }), el("span", { text: String(value) }));
  }

  // ---------- new review ----------

  function renderNew() {
    setNav("new");
    var mode = "file";
    var fileInput = el("input", { type: "file", id: "file", accept: status.suffixes.join(",") });
    var textArea = el("textarea", { id: "text", rows: "12", placeholder: "Paste the full paper text here." });
    var venueArea = el("textarea", { id: "venue", rows: "4", placeholder: "Leave empty for the general review, or paste the venue's review criteria." });
    var providerSelect = el("select", { id: "provider" }, status.providers.map(function (p) {
      return el("option", { value: p, selected: p === status.default_provider ? "selected" : null, text: p + (status.local_providers.indexOf(p) >= 0 ? " (local)" : " (cloud)") });
    }));
    var providerNote = el("div", {});
    function updateNote() {
      providerNote.textContent = "";
      var n = providerNotice(providerSelect.value);
      if (n) providerNote.appendChild(n);
    }
    providerSelect.addEventListener("change", updateNote);
    updateNote();

    var reviewers = el("select", { id: "reviewers" }, [1, 2, 3, 4].map(function (n) {
      return el("option", { value: String(n), text: n === 1 ? "1 (one reviewer)" : n + " (main reviewer + " + (n - 1) + " extra with a different focus)" });
    }));
    var refs = el("input", { type: "checkbox", id: "check_references" });
    var cites = el("input", { type: "checkbox", id: "check_citations" });
    var novelty = el("input", { type: "checkbox", id: "check_novelty" });
    var errorBox = el("div", {});
    var submit = el("button", { class: "primary", type: "submit", text: "Start review" });

    var modeFile = el("button", { class: "secondary", type: "button", text: "Upload a file" });
    var modeText = el("button", { class: "secondary", type: "button", text: "Paste text" });
    var fileBox = el("div", {}, el("label", { for: "file", text: "Paper file" }), fileInput, el("div", { class: "hint", text: "Accepted: .txt, .pdf, .docx, .tex (up to " + status.max_upload_mb + " MB)." }));
    var textBox = el("div", { hidden: true }, el("label", { for: "text", text: "Paper text" }), textArea);

    function setMode(m) {
      mode = m;
      fileBox.hidden = m !== "file";
      textBox.hidden = m !== "text";
      modeFile.classList.toggle("active", m === "file");
      modeText.classList.toggle("active", m === "text");
    }
    modeFile.addEventListener("click", function () { setMode("file"); });
    modeText.addEventListener("click", function () { setMode("text"); });
    setMode("file");

    var form = el("form", {
      onsubmit: function (event) {
        event.preventDefault();
        errorBox.textContent = "";
        submit.disabled = true;
        var payloadPromise;
        if (mode === "file") {
          var f = fileInput.files && fileInput.files[0];
          if (!f) { showError("Choose a paper file first."); return; }
          payloadPromise = readAsBase64(f).then(function (b64) {
            return { filename: f.name, content_base64: b64 };
          });
        } else {
          payloadPromise = Promise.resolve({ text: textArea.value });
        }
        payloadPromise.then(function (part) {
          var body = Object.assign(part, {
            venue: venueArea.value,
            provider: providerSelect.value,
            reviewers: parseInt(reviewers.value, 10),
            check_references: refs.checked,
            check_citations: cites.checked,
            check_novelty: novelty.checked,
          });
          return api("POST", "/api/reviews", body);
        }).then(function (res) {
          if (!res || !res.ok) { showError((res && res.data && res.data.error) || "The review could not be started."); return; }
          location.hash = "#/review/" + res.data.id;
        }).catch(function () {
          showError("The review could not be started. Is the app still running?");
        });
      }
    }, errorBox,
      el("div", { class: "card" },
        el("h2", { text: "Paper" }),
        el("div", { class: "actions" }, modeFile, modeText),
        fileBox, textBox,
        el("label", { for: "venue", text: "Venue profile " }), el("span", { class: "hint", text: "(optional)" }), venueArea
      ),
      el("div", { class: "card" },
        el("h2", { text: "Options" }),
        el("label", { for: "provider", text: "Provider" }), providerSelect, providerNote,
        el("label", { for: "reviewers", text: "Reviewers" }), reviewers,
        el("label", { text: "Extra checks" }),
        el("div", { class: "checks" },
          el("label", {}, refs, "Reference structure"),
          el("label", {}, cites, "In-text citations vs reference list"),
          el("label", {}, novelty, "Novelty claims")
        )
      ),
      el("div", { class: "actions" }, submit)
    );

    show(el("div", {},
      el("h1", { text: "New review" }),
      el("p", { class: "subtitle", text: "Upload a paper or paste its text. The review runs on this computer unless you choose a cloud provider." }),
      form
    ));
  }

  function showError(message) {
    var box = document.querySelector("form .notice.error");
    if (!box) {
      box = el("div", { class: "notice error" });
      var form = document.querySelector("form");
      if (form) form.insertBefore(box, form.firstChild);
    }
    box.textContent = message;
    var submit = document.querySelector("form button.primary");
    if (submit) submit.disabled = false;
  }

  // ---------- history ----------

  function renderHistory() {
    setNav("history");
    api("GET", "/api/reviews").then(function (res) {
      var list = (res.data && res.data.reviews) || [];
      var body;
      if (!list.length) {
        body = el("div", { class: "empty" }, "No reviews yet in this session. ", el("a", { href: "#/new", text: "Start one" }), ".");
      } else {
        body = el("table", {},
          el("thead", {}, el("tr", {}, el("th", { text: "Paper" }), el("th", { text: "Status" }), el("th", { text: "Provider" }), el("th", { text: "Started" }), el("th", { text: "Time" }))),
          el("tbody", {}, list.map(function (r) {
            return el("tr", { class: "clickable", onclick: function () { location.hash = "#/review/" + r.id; } },
              el("td", { text: r.title }),
              el("td", {}, statusBadge(r.status)),
              el("td", { text: r.provider }),
              el("td", { text: formatTime(r.created) }),
              el("td", { text: r.elapsed ? r.elapsed + " s" : "" }));
          }))
        );
      }
      show(el("div", {}, el("h1", { text: "Reviews" }), el("p", { class: "subtitle", text: "Reviews from this session. They are kept in memory and are lost when the app stops." }), el("div", { class: "card" }, body)));
    });
  }

  // ---------- one review ----------

  function renderReview(id) {
    setNav("");
    api("GET", "/api/reviews/" + encodeURIComponent(id)).then(function (res) {
      if (!res.ok) {
        show(el("div", {}, el("h1", { text: "Review" }), el("div", { class: "notice error", text: (res.data && res.data.error) || "Review not found." })));
        return;
      }
      var job = res.data;
      if (job.status === "queued" || job.status === "running") {
        renderRunning(job);
        if (!pollTimer) pollTimer = setInterval(function () {
          if (location.hash === "#/review/" + id) renderReview(id);
        }, 1500);
      } else {
        if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
        renderFinished(job);
      }
    });
  }

  function renderRunning(job) {
    show(el("div", {},
      el("h1", { text: job.title }),
      el("div", { class: "meta" }, statusBadge(job.status), el("span", { text: "Provider: " + job.provider }), el("span", { text: "Elapsed: " + job.elapsed + " s" })),
      el("div", { class: "card", style: "margin-top:1rem" },
        el("div", { class: "spinner" }),
        el("p", { text: job.status === "queued" ? "Waiting to start." : "Reviewing the paper. This can take several minutes with a local model." }),
        el("p", { class: "hint", text: "The pipeline does not report step-by-step progress, so this page shows elapsed time. It refreshes every 1.5 seconds." })
      )
    ));
  }

  function renderFinished(job) {
    setNav("");
    var header = el("div", {},
      el("h1", { text: job.title }),
      el("div", { class: "meta" }, statusBadge(job.status), el("span", { text: "Provider: " + job.provider }), el("span", { text: "Time: " + job.elapsed + " s" }), el("span", { text: "Started: " + formatTime(job.created) })),
      el("div", { class: "actions" },
        el("a", { class: "button", href: "/api/reviews/" + job.id + "/export", download: "", text: "Export JSON" }),
        el("a", { class: "button", href: "#/history", text: "All reviews" }))
    );
    if (job.status === "failed") {
      show(el("div", {}, header, el("div", { class: "notice error", text: job.error || "Review failed." })));
      return;
    }
    var result = job.result || {};
    var tabs = [
      ["summary", "Summary"],
      ["verification", "Verification"],
      ["checks", "Checks"],
      ["revision", "Revision"]
    ];
    var content = el("div", {});
    var tabButtons = [];
    function select(name) {
      tabButtons.forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-tab") === name); });
      content.textContent = "";
      var builders = { summary: summaryTab, verification: verificationTab, checks: checksTab, revision: function () { return revisionTab(job); } };
      content.appendChild(builders[name](job, result));
    }
    tabButtons = tabs.map(function (t) {
      return el("button", { "data-tab": t[0], onclick: function () { select(t[0]); }, text: t[1] });
    });
    show(el("div", {}, header, el("div", { class: "tabs" }, tabButtons), content));
    select("summary");
  }

  function summaryTab(job, result) {
    if (!result.parsed) {
      return el("div", {}, el("div", { class: "notice info", text: "The model's output did not match the expected sections. The cleaned text is shown as is." }), pre(result.text));
    }
    var sections = [
      ["Summary", result.summary],
      ["Strengths", result.strengths],
      ["Weaknesses", result.weaknesses],
    ];
    return el("div", {},
      el("div", { class: "card" },
        el("h2", { style: "margin-top:0", text: "Recommendation" }),
        recBadge(result.recommendation),
        el("p", { class: "section-text", text: result.recommendation || "" })
      ),
      sections.map(function (s) {
        return el("div", { class: "card" }, el("h2", { style: "margin-top:0", text: s[0] }), el("p", { class: "section-text", text: s[1] || "" }));
      })
    );
  }

  function verificationTab(job, result) {
    var v = result.verification;
    if (!v) return el("div", { class: "empty", text: "No verification data for this review." });
    var quotes = v.quotes || [];
    var invalid = v.invalid_markers || [];
    var rows = quotes.map(function (q) {
      return el("tr", {},
        el("td", { text: q.quote }),
        el("td", {}, el("span", { class: "badge " + (q.found ? "ok" : "bad"), text: q.found ? "Found in paper" : "Not found" })));
    });
    return el("div", {},
      el("div", { class: "stats" },
        el("div", { class: "stat" }, el("div", { class: "n", text: String(v.quotes_checked || 0) }), el("div", { class: "l", text: "Quotes checked" })),
        el("div", { class: "stat" }, el("div", { class: "n", text: String(v.quotes_not_found || 0) }), el("div", { class: "l", text: "Quotes not found in paper" })),
        el("div", { class: "stat" }, el("div", { class: "n", text: String(invalid.length) }), el("div", { class: "l", text: "Invalid paragraph markers" }))
      ),
      invalid.length ? el("div", { class: "notice error", text: "Cited paragraph markers that do not exist: " + invalid.map(function (m) { return "[\u00b6" + m + "]"; }).join(", ") }) : el("div", { class: "notice ok", text: "Every cited paragraph marker exists in the paper." }),
      quotes.length ? el("div", { class: "card" }, el("table", {},
        el("thead", {}, el("tr", {}, el("th", { text: "Quote from the review" }), el("th", { text: "Check" }))),
        el("tbody", {}, rows))) : el("div", { class: "empty", text: "The review quoted no text from the paper." })
    );
  }

  function checksTab(job, result) {
    var items = [
      ["Format check (venue)", result.format_report],
      ["Reference structure", result.reference_checks],
      ["In-text citations", result.citation_checks],
      ["Novelty claims", result.novelty],
      ["Re-review comparison", result.re_review],
      ["Reviewer panel", result.panel],
    ].filter(function (i) { return i[1] !== undefined && i[1] !== null; });
    if (!items.length) {
      return el("div", { class: "empty", text: "No extra checks were run. Turn them on under New review." });
    }
    return el("div", {}, items.map(function (i) {
      return el("div", { class: "card" }, el("h2", { style: "margin-top:0", text: i[0] }), pre(JSON.stringify(i[1], null, 2)));
    }));
  }

  function revisionTab(job, result) {
    var plan = job.plan;
    if (!plan || !plan.items) {
      return el("div", { class: "empty", text: "No revision plan. It is built only when the review parsed into sections." });
    }
    var selects = {};
    var responses = {};
    var rows = plan.items.map(function (item) {
      var sel = el("select", {}, revision_statuses().map(function (s) {
        return el("option", { value: s, selected: s === item.status ? "selected" : null, text: s });
      }));
      var txt = el("textarea", { rows: "2", placeholder: "Describe the change made, or why the comment does not apply." });
      txt.value = item.response || "";
      selects[item.id] = sel;
      responses[item.id] = txt;
      return el("tr", {}, el("td", { text: item.id }), el("td", { text: item.comment }), el("td", {}, sel), el("td", {}, txt));
    });
    var message = el("div", {});
    var letterBox = el("div", {});
    var saveBtn = el("button", { class: "primary", type: "button", text: "Save plan" });
    saveBtn.addEventListener("click", function () {
      var items = plan.items.map(function (item) {
        return { id: item.id, status: selects[item.id].value, response: responses[item.id].value };
      });
      saveBtn.disabled = true;
      api("PUT", "/api/reviews/" + job.id + "/plan", { items: items }).then(function (res) {
        saveBtn.disabled = false;
        if (res.ok) {
          message.textContent = "";
          message.appendChild(el("div", { class: "notice ok", text: "Plan saved for this session." }));
        } else {
          message.textContent = "";
          message.appendChild(el("div", { class: "notice error", text: res.data.error || "Could not save the plan." }));
        }
      });
    });
    var letterBtn = el("button", { class: "secondary", type: "button", text: "Build response letter" });
    letterBtn.addEventListener("click", function () {
      fetch("/api/reviews/" + job.id + "/letter").then(function (r) {
        return r.text().then(function (t) { return { ok: r.ok, text: t }; });
      }).then(function (res) {
        letterBox.textContent = "";
        if (!res.ok) { letterBox.appendChild(el("div", { class: "notice error", text: res.text })); return; }
        var blob = new Blob([res.text], { type: "text/markdown" });
        var url = URL.createObjectURL(blob);
        letterBox.appendChild(el("h2", { text: "Response letter (draft)" }));
        letterBox.appendChild(el("a", { class: "button", href: url, download: "response-letter.md", text: "Download .md" }));
        letterBox.appendChild(pre(res.text));
      });
    });
    return el("div", {},
      el("p", { class: "hint", text: "Statuses and responses are yours to write. PeerSight does not decide whether a weakness has been fixed." }),
      el("div", { class: "card" }, el("table", {},
        el("thead", {}, el("tr", {}, el("th", { text: "Item" }), el("th", { text: "Reviewer comment" }), el("th", { text: "Status" }), el("th", { text: "Your response" }))),
        el("tbody", {}, rows))),
      message,
      el("div", { class: "actions" }, saveBtn, letterBtn),
      letterBox
    );
  }

  function revision_statuses() {
    return ["open", "addressed", "partly addressed", "not addressed", "rebutted"];
  }

  // ---------- routing ----------

  function route() {
    var h = location.hash || "#/new";
    if (!status) {
      api("GET", "/api/status").then(function (res) {
        if (!res.ok) { show(el("div", { class: "notice error", text: "The app could not load its settings." })); return; }
        status = res.data;
        document.getElementById("version").textContent = "v" + status.version;
        route();
      });
      return;
    }
    var m = h.match(/^#\/review\/([0-9a-f]{32})$/);
    if (m) return renderReview(m[1]);
    if (h === "#/history") return renderHistory();
    return renderNew();
  }

  window.addEventListener("hashchange", route);
  route();
})();
