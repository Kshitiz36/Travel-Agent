(() => {
  const DEFAULT_TRIP = {
    tripFrom: "Hyderabad",
    tripTo: "Bali",
    tripType: "Family trip",
    startDate: "2027-01-02",
    durationDays: 10,
    budget: 250000,
    adults: 2,
    children: 1,
    comfort: "normal / moderate",
    guide: "yes",
    medical: "No",
  };

  const DEFAULT_STEPS = [
    { node: "members_collector", label: "Preparing traveler profile" },
    { node: "trip_planner", label: "Building itinerary and budget allocation" },
    { node: "travel_ticket", label: "Planning outbound, return, and local transport" },
    { node: "hotel_booking", label: "Selecting safe, budget-matched stays" },
    { node: "spot_recommendation", label: "Curating attractions, food, and shopping" },
    { node: "trip_summary", label: "Compiling final travel dossier" },
    { node: "email_sender", label: "Sending itinerary to your email" },
  ];

  const state = {
    comfort: "normal / moderate",
    guide: "yes",
    activeTab: "summary",
    showRaw: false,
    result: null,
    elapsed: null,
    running: false,
  };

  const el = (id) => document.getElementById(id);

  const form = el("tripForm");
  const submitBtn = el("submitBtn");
  const formError = el("formError");
  const progressCard = el("progressCard");
  const progressSpinner = el("progressSpinner");
  const progressTitle = el("progressTitle");
  const progressCount = el("progressCount");
  const progressBar = el("progressBar");
  const stepList = el("stepList");
  const errorCard = el("errorCard");
  const errorDetail = el("errorDetail");
  const resultsSection = el("resultsSection");
  const emptyState = el("emptyState");
  const tabContentRendered = el("tabContentRendered");
  const tabContentRaw = el("tabContentRaw");
  const toggleRawBtn = el("toggleRawBtn");
  const toastEl = el("toast");

  let toastTimer = null;

  function showToast(message) {
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.hidden = true;
    }, 2400);
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInline(text) {
    let out = escapeHtml(text);
    out = out.replace(/`([^`]+)`/g, "<code>$1</code>");
    out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    out = out.replace(/__([^_]+)__/g, "<strong>$1</strong>");
    out = out.replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");
    out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    return out;
  }

  function isTableSeparator(line) {
    const trimmed = line.trim();
    if (!trimmed.includes("-")) return false;
    return /^\|?[\s:|\-]+\|?$/.test(trimmed);
  }

  function splitTableRow(line) {
    let trimmed = line.trim();
    if (trimmed.startsWith("|")) trimmed = trimmed.slice(1);
    if (trimmed.endsWith("|")) trimmed = trimmed.slice(0, -1);
    return trimmed.split("|").map((cell) => cell.trim());
  }

  function renderMarkdown(md) {
    if (!md) return "<p><em>No content generated for this section.</em></p>";
    const lines = String(md).replace(/\r\n/g, "\n").split("\n");
    const html = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed) {
        i++;
        continue;
      }

      if (trimmed.startsWith("```")) {
        const codeLines = [];
        i++;
        while (i < lines.length && !lines[i].trim().startsWith("```")) {
          codeLines.push(escapeHtml(lines[i]));
          i++;
        }
        i++;
        html.push(`<pre><code>${codeLines.join("\n")}</code></pre>`);
        continue;
      }

      if (/^(---+|\*\*\*+|___+)$/.test(trimmed)) {
        html.push("<hr>");
        i++;
        continue;
      }

      const headingMatch = trimmed.match(/^(#{1,4})\s+(.*)$/);
      if (headingMatch) {
        const level = headingMatch[1].length;
        html.push(`<h${level}>${formatInline(headingMatch[2])}</h${level}>`);
        i++;
        continue;
      }

      if (
        trimmed.includes("|") &&
        i + 1 < lines.length &&
        isTableSeparator(lines[i + 1])
      ) {
        const headers = splitTableRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim() !== "") {
          rows.push(splitTableRow(lines[i]));
          i++;
        }
        const thead = `<thead><tr>${headers.map((h) => `<th>${formatInline(h)}</th>`).join("")}</tr></thead>`;
        const tbody = `<tbody>${rows
          .map(
            (r) =>
              `<tr>${headers.map((_, idx) => `<td>${formatInline(r[idx] || "")}</td>`).join("")}</tr>`
          )
          .join("")}</tbody>`;
        html.push(`<div class="table-wrap"><table>${thead}${tbody}</table></div>`);
        continue;
      }

      if (trimmed.startsWith(">")) {
        const quoteLines = [];
        while (i < lines.length && lines[i].trim().startsWith(">")) {
          quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
          i++;
        }
        html.push(`<blockquote>${quoteLines.map(formatInline).join("<br>")}</blockquote>`);
        continue;
      }

      if (/^[-*+]\s+/.test(trimmed)) {
        const items = [];
        while (i < lines.length && /^[-*+]\s+/.test(lines[i].trim())) {
          items.push(`<li>${formatInline(lines[i].trim().replace(/^[-*+]\s+/, ""))}</li>`);
          i++;
        }
        html.push(`<ul>${items.join("")}</ul>`);
        continue;
      }

      if (/^\d+\.\s+/.test(trimmed)) {
        const items = [];
        while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
          items.push(`<li>${formatInline(lines[i].trim().replace(/^\d+\.\s+/, ""))}</li>`);
          i++;
        }
        html.push(`<ol>${items.join("")}</ol>`);
        continue;
      }

      const para = [];
      while (i < lines.length) {
        const next = lines[i].trim();
        if (
          !next ||
          next.startsWith("```") ||
          /^(#{1,4})\s+/.test(next) ||
          /^(---+|\*\*\*+|___+)$/.test(next) ||
          next.startsWith(">") ||
          /^[-*+]\s+/.test(next) ||
          /^\d+\.\s+/.test(next) ||
          (next.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1]))
        ) {
          break;
        }
        para.push(formatInline(next));
        i++;
      }
      html.push(`<p>${para.join("<br>")}</p>`);
    }

    return html.join("\n");
  }

  function formatDateHuman(isoDate) {
    if (!isoDate) return "";
    const parts = isoDate.split("-").map(Number);
    if (parts.length !== 3) return isoDate;
    const d = new Date(parts[0], parts[1] - 1, parts[2]);
    return d.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "long",
      year: "numeric",
    });
  }

  function setSegmented(attr, value) {
    document.querySelectorAll(`[data-${attr}]`).forEach((btn) => {
      const active = btn.dataset[attr] === value;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-checked", String(active));
    });
  }

  function initDefaults() {
    const p = DEFAULT_TRIP;
    el("tripFrom").value = p.tripFrom;
    el("tripTo").value = p.tripTo;
    el("tripType").value = p.tripType;
    el("startDate").value = p.startDate;
    el("durationDays").value = p.durationDays;
    el("budget").value = p.budget;
    el("adults").value = p.adults;
    el("children").value = p.children;
    el("medical").value = p.medical;
    state.comfort = p.comfort;
    state.guide = p.guide;
    setSegmented("comfort", p.comfort);
    setSegmented("guide", p.guide);
  }

  function initSteps(steps) {
    stepList.innerHTML = "";
    steps.forEach((step) => {
      const li = document.createElement("li");
      li.className = "step-item";
      li.dataset.node = step.node;
      li.innerHTML = `<span class="step-name"><span class="step-dot"></span>${escapeHtml(step.label)}</span><span class="step-time"></span>`;
      stepList.appendChild(li);
    });
  }

  function markStepDone(node, elapsed) {
    const li = stepList.querySelector(`[data-node="${node}"]`);
    if (!li) return;
    li.classList.add("done");
    const timeEl = li.querySelector(".step-time");
    if (timeEl) timeEl.textContent = `${elapsed}s`;
  }

  function renderActiveTab() {
    if (!state.result) return;
    const text = state.result[state.activeTab] || "";
    tabContentRendered.innerHTML = renderMarkdown(text);
    tabContentRaw.textContent = text || "No content generated for this section.";
    tabContentRendered.hidden = state.showRaw;
    tabContentRaw.hidden = !state.showRaw;
    toggleRawBtn.textContent = state.showRaw ? "View formatted" : "View raw";
  }

  function renderEmailStatus(status) {
    const banner = el("emailStatusBanner");
    if (!status || !status.message) {
      banner.hidden = true;
      return;
    }
    banner.hidden = false;
    if (status.sent) {
      banner.className = "alert alert-success";
      banner.textContent = `✓ ${status.message}`;
    } else if (status.skipped) {
      banner.className = "alert alert-warning";
      banner.textContent = status.message;
    } else {
      banner.className = "alert alert-warning";
      banner.textContent = `Email not sent: ${status.message}`;
    }
  }

  function showResults(result, elapsed) {
    state.result = result;
    state.elapsed = elapsed;
    const m = result.members || {};

    el("kpiRoute").textContent = `${m.Trip_from || "?"} → ${m.Trip_To || "?"}`;
    el("kpiDuration").textContent = `${m.Duration_days || "?"} days`;
    el("kpiDate").textContent = m.expected_plan_date ? `Starting ${m.expected_plan_date}` : "";
    el("kpiTravelers").textContent = `${m.People || "?"} people`;
    el("kpiBreakdown").textContent = `${m.Adult || 0} adults, ${m.children || 0} children`;
    el("kpiBudget").textContent = `₹${Number(m.budget || 0).toLocaleString("en-IN")}`;
    el("resultMeta").textContent = `Generated in ${elapsed}s · Verify live prices and availability before booking.`;

    renderEmailStatus(result.email_status);
    emptyState.hidden = true;
    resultsSection.hidden = false;
    renderActiveTab();
  }

  function setRunning(isRunning) {
    state.running = isRunning;
    submitBtn.disabled = isRunning;
    submitBtn.querySelector(".btn-label").textContent = isRunning
      ? "Generating plan..."
      : "Generate trip plan";
  }

  async function loadStatus() {
    const badge = el("statusBadge");
    const searchBadge = el("searchBadge");
    const emailBadge = el("emailBadge");
    const modelLabel = el("modelLabel");
    const apiWarning = el("apiWarning");
    const searchHint = el("searchHint");
    const emailHint = el("emailHint");
    try {
      const res = await fetch("/api/status");
      const data = await res.json();
      modelLabel.textContent = data.model;
      modelLabel.hidden = false;
      if (data.api_key_configured) {
        badge.className = "badge badge-ok";
        badge.textContent = "API key ready";
        apiWarning.hidden = true;
      } else {
        badge.className = "badge badge-err";
        badge.textContent = "API key missing";
        apiWarning.hidden = false;
      }
      searchBadge.hidden = false;
      if (data.serper_configured) {
        searchBadge.className = "badge badge-ok";
        searchBadge.textContent = "Live search on";
        searchHint.hidden = true;
      } else {
        searchBadge.className = "badge badge-neutral";
        searchBadge.textContent = "Live search off";
        searchHint.hidden = false;
      }
      emailBadge.hidden = false;
      if (data.email_configured) {
        emailBadge.className = "badge badge-ok";
        emailBadge.textContent = "Email on";
        emailHint.hidden = true;
      } else {
        emailBadge.className = "badge badge-neutral";
        emailBadge.textContent = "Email off";
        emailHint.hidden = false;
      }
    } catch {
      badge.className = "badge badge-err";
      badge.textContent = "Server offline";
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (state.running) return;

    formError.hidden = true;
    errorCard.hidden = true;

    const tripFrom = el("tripFrom").value.trim();
    const tripTo = el("tripTo").value.trim();
    const userEmail = el("userEmail").value.trim();
    const adults = parseInt(el("adults").value, 10) || 1;
    const children = Math.max(0, parseInt(el("children").value, 10) || 0);
    const durationDays = Math.max(1, parseInt(el("durationDays").value, 10) || 1);
    const budget = Math.max(1000, parseInt(el("budget").value, 10) || 5000);
    const startDateRaw = el("startDate").value;

    if (!tripFrom || !tripTo) {
      formError.textContent = "Enter both an origin city and a destination.";
      formError.hidden = false;
      return;
    }

    if (!userEmail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(userEmail)) {
      formError.textContent = "Enter a valid email address to receive your itinerary.";
      formError.hidden = false;
      el("userEmail").focus();
      return;
    }

    const members = {
      People: adults + children,
      Adult: adults,
      children,
      Trip_from: tripFrom,
      Trip_To: tripTo,
      Type_of_trip: el("tripType").value,
      Duration_days: durationDays,
      budget,
      Guide_needed: state.guide,
      Allergy_or_Medical_condition: el("medical").value.trim() || "No",
      Comfort_type: state.comfort,
      expected_plan_date: formatDateHuman(startDateRaw),
    };

    setRunning(true);
    progressCard.hidden = false;
    progressSpinner.hidden = false;
    progressTitle.textContent = "Planning your trip...";
    progressCount.textContent = `0 / ${DEFAULT_STEPS.length} steps`;
    progressBar.style.width = "4%";
    initSteps(DEFAULT_STEPS);

    try {
      const response = await fetch("/plan-trip/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ initial_state: { email: userEmail, members } }),
      });

      if (!response.ok || !response.body) {
        throw new Error(`Server returned ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const chunk of parts) {
          const line = chunk.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          const payload = JSON.parse(line.slice(6));

          if (payload.event === "start" && Array.isArray(payload.steps)) {
            initSteps(payload.steps);
            progressCount.textContent = `0 / ${payload.total} steps`;
          } else if (payload.event === "step") {
            markStepDone(payload.node, payload.elapsed);
            const pct = Math.round((payload.completed / payload.total) * 100);
            progressBar.style.width = `${pct}%`;
            progressCount.textContent = `${payload.completed} / ${payload.total} steps`;
          } else if (payload.event === "done") {
            progressSpinner.hidden = true;
            progressTitle.textContent = `Trip plan ready in ${payload.elapsed}s`;
            progressBar.style.width = "100%";
            showResults(payload.result, payload.elapsed);
            showToast("Trip itinerary generated!");
          } else if (payload.event === "error") {
            throw new Error(payload.detail || "Pipeline error");
          }
        }
      }
    } catch (err) {
      progressSpinner.hidden = true;
      progressTitle.textContent = "Trip planning failed";
      errorDetail.textContent = err.message || String(err);
      errorCard.hidden = false;
    } finally {
      setRunning(false);
    }
  }

  document.querySelectorAll("[data-comfort]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.comfort = btn.dataset.comfort;
      setSegmented("comfort", state.comfort);
    });
  });

  document.querySelectorAll("[data-guide]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.guide = btn.dataset.guide;
      setSegmented("guide", state.guide);
    });
  });

  document.querySelectorAll("[data-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
      state.activeTab = tab.dataset.tab;
      document.querySelectorAll("[data-tab]").forEach((t) => {
        const active = t === tab;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", String(active));
      });
      renderActiveTab();
    });
  });

  toggleRawBtn.addEventListener("click", () => {
    state.showRaw = !state.showRaw;
    renderActiveTab();
  });

  el("downloadBtn").addEventListener("click", () => {
    if (!state.result) return;
    const content = state.result.summary || "";
    const dest = (state.result.members?.Trip_To || "trip")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "");
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${dest || "trip"}-itinerary.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  el("emailBtn").addEventListener("click", async () => {
    if (!state.result) return;
    const email = el("userEmail").value.trim();
    if (!email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
      showToast("Enter a valid email address above first");
      el("userEmail").focus();
      return;
    }
    const btn = el("emailBtn");
    btn.disabled = true;
    btn.textContent = "Sending...";
    try {
      const res = await fetch("/send-email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          summary: state.result.summary || "",
          members: state.result.members || {},
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        renderEmailStatus({ sent: false, skipped: false, message: data.detail || "Failed to send email." });
        showToast("Email could not be sent");
      } else {
        renderEmailStatus(data);
        showToast(data.message || "Email sent!");
      }
    } catch (err) {
      renderEmailStatus({ sent: false, skipped: false, message: err.message || String(err) });
      showToast("Email could not be sent");
    } finally {
      btn.disabled = false;
      btn.textContent = "Resend email";
    }
  });

  el("copyBtn").addEventListener("click", async () => {
    if (!state.result) return;
    try {
      await navigator.clipboard.writeText(state.result[state.activeTab] || "");
      showToast("Copied Markdown to clipboard");
    } catch {
      showToast("Clipboard unavailable — use Download instead");
    }
  });

  el("clearBtn").addEventListener("click", () => {
    state.result = null;
    state.elapsed = null;
    resultsSection.hidden = true;
    progressCard.hidden = true;
    errorCard.hidden = true;
    emptyState.hidden = false;
  });

  form.addEventListener("submit", handleSubmit);

  initDefaults();
  loadStatus();
})();
