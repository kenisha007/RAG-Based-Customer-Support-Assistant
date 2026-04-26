const chatLog = document.querySelector("#chat-log");
const askForm = document.querySelector("#ask-form");
const queryInput = document.querySelector("#query-input");
const ingestBtn = document.querySelector("#ingest-btn");
const pdfInput = document.querySelector("#pdf-input");
const dropzone = document.querySelector(".dropzone");
const ingestNote = document.querySelector("#ingest-note");
const pdfStatus = document.querySelector("#pdf-status");
const indexStatus = document.querySelector("#index-status");
const modePill = document.querySelector("#mode-pill");
const traceState = document.querySelector("#trace-state");
const traceSteps = Array.from(document.querySelectorAll(".trace-step"));
const intentValue = document.querySelector("#intent-value");
const confidenceValue = document.querySelector("#confidence-value");
const routeValue = document.querySelector("#route-value");
const confidenceMeter = document.querySelector("#confidence-meter");
const sourcesEl = document.querySelector("#sources");
const sourceCount = document.querySelector("#source-count");
const sampleBtn = document.querySelector("#sample-btn");
const choosePdfBtn = document.querySelector("#choose-pdf-btn");
const selectedFile = document.querySelector("#selected-file");

const samples = [
  "How do I fix a paper jam?",
  "How do I pair the printer with my phone?",
  "How do I charge the device?",
  "I want to talk to a human agent.",
];

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[char]);
}

function setTrace(position, label = "idle") {
  traceState.textContent = label;
  traceSteps.forEach((step, index) => {
    step.classList.toggle("done", index < position);
    step.classList.toggle("active", index === position);
  });
}

function appendMessage(role, text, typing = false) {
  const article = document.createElement("article");
  article.className = `message ${role}`;
  article.innerHTML = `
    <div class="avatar">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        ${role === "user"
          ? '<path d="M20 21a8 8 0 0 0-16 0"></path><circle cx="12" cy="7" r="4"></circle>'
          : '<path d="M12 3 5 7v10l7 4 7-4V7l-7-4Z"></path><path d="M9 12h6"></path><path d="M9 9h.01"></path><path d="M15 9h.01"></path>'}
      </svg>
    </div>
    <div class="bubble">
      <span>${role === "user" ? "You" : "Assistant"}</span>
      ${typing ? '<div class="typing"><i></i><i></i><i></i></div>' : `<p>${escapeHtml(text)}</p>`}
    </div>
  `;
  chatLog.append(article);
  chatLog.scrollTop = chatLog.scrollHeight;
  return article;
}

function updateMeta(data) {
  intentValue.textContent = data.intent || "-";
  confidenceValue.textContent = typeof data.confidence === "number" ? data.confidence.toFixed(3) : "-";
  routeValue.textContent = data.escalated ? "HITL escalation" : "Automated answer";
  confidenceMeter.style.width = `${Math.max(0, Math.min(1, data.confidence || 0)) * 100}%`;
  sourceCount.textContent = String(data.sources?.length || 0);

  if (!data.sources?.length) {
    sourcesEl.className = "sources empty";
    sourcesEl.textContent = "No context returned.";
    return;
  }

  sourcesEl.className = "sources";
  sourcesEl.innerHTML = data.sources.map((source, index) => `
    <article class="source-card" style="animation-delay:${index * 45}ms">
      <strong>${escapeHtml(source.source.split("/").pop() || source.source)}</strong>
      <span>Page ${escapeHtml(String(source.page))}</span>
      <p>${escapeHtml(source.preview)}</p>
    </article>
  `).join("");
}

async function refreshStatus() {
  const response = await fetch("/api/status");
  const data = await response.json();
  modePill.textContent = data.mode;
  pdfStatus.textContent = data.pdf_exists ? "Ready" : "Missing";
  indexStatus.textContent = data.local_index_exists ? "Built" : "Not built";
}

function setSelectedFile(file) {
  if (!file) {
    selectedFile.textContent = "No file selected";
    return;
  }
  selectedFile.textContent = file.name;
  ingestNote.textContent = `${file.name} selected. Click Ingest PDF.`;
  pdfStatus.textContent = "Selected";
  indexStatus.textContent = "Needs ingest";
}

async function ingest() {
  ingestBtn.disabled = true;
  ingestNote.textContent = "Extracting pages, chunking text, and building the retrieval index...";
  setTrace(1, "ingesting");
  try {
    let response;
    if (pdfInput.files[0]) {
      const form = new FormData();
      form.append("file", pdfInput.files[0]);
      response = await fetch("/api/ingest", { method: "POST", body: form });
    } else {
      response = await fetch("/api/ingest", { method: "POST" });
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Ingestion failed.");
    ingestNote.textContent = `Indexed ${data.pages} pages into ${data.chunks} chunks.`;
    appendMessage("assistant", `Knowledge base indexed: ${data.pages} pages, ${data.chunks} chunks. Ask me something from the document.`);
    setTrace(2, "indexed");
    await refreshStatus();
  } catch (error) {
    ingestNote.textContent = error.message;
    appendMessage("assistant", error.message);
    setTrace(0, "error");
  } finally {
    ingestBtn.disabled = false;
  }
}

async function ask(query) {
  appendMessage("user", query);
  const loader = appendMessage("assistant", "", true);
  queryInput.value = "";
  queryInput.disabled = true;
  setTrace(1, "retrieving");

  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Question failed.");
    setTrace(2, data.escalated ? "escalated" : "answered");
    loader.querySelector(".bubble").innerHTML = `<span>Assistant</span><p>${escapeHtml(data.answer)}</p>`;
    updateMeta(data);
  } catch (error) {
    setTrace(0, "error");
    loader.querySelector(".bubble").innerHTML = `<span>Assistant</span><p>${escapeHtml(error.message)}</p>`;
  } finally {
    queryInput.disabled = false;
    queryInput.focus();
    chatLog.scrollTop = chatLog.scrollHeight;
  }
}

ingestBtn.addEventListener("click", ingest);

choosePdfBtn.addEventListener("click", () => {
  pdfInput.click();
});

dropzone.addEventListener("click", (event) => {
  if (event.target !== choosePdfBtn && event.target !== pdfInput) {
    pdfInput.click();
  }
});

askForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const query = queryInput.value.trim();
  if (query) ask(query);
});

sampleBtn.addEventListener("click", () => {
  const sample = samples[Math.floor(Math.random() * samples.length)];
  queryInput.value = sample;
  queryInput.focus();
});

pdfInput.addEventListener("change", () => {
  setSelectedFile(pdfInput.files[0]);
});

["dragenter", "dragover"].forEach((name) => {
  dropzone.addEventListener(name, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((name) => {
  dropzone.addEventListener(name, () => dropzone.classList.remove("dragover"));
});

dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  if (event.dataTransfer.files[0]) {
    const transfer = new DataTransfer();
    transfer.items.add(event.dataTransfer.files[0]);
    pdfInput.files = transfer.files;
    setSelectedFile(pdfInput.files[0]);
  }
});

function animateCanvas() {
  const canvas = document.querySelector("#signal-canvas");
  const ctx = canvas.getContext("2d");
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let points = [];

  function resize() {
    canvas.width = window.innerWidth * devicePixelRatio;
    canvas.height = window.innerHeight * devicePixelRatio;
    canvas.style.width = `${window.innerWidth}px`;
    canvas.style.height = `${window.innerHeight}px`;
    ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
    points = Array.from({ length: Math.min(70, Math.floor(window.innerWidth / 18)) }, () => ({
      x: Math.random() * window.innerWidth,
      y: Math.random() * window.innerHeight,
      vx: (Math.random() - 0.5) * 0.32,
      vy: (Math.random() - 0.5) * 0.32,
    }));
  }

  function frame() {
    ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
    ctx.lineWidth = 1;
    for (const point of points) {
      if (!prefersReduced) {
        point.x += point.vx;
        point.y += point.vy;
      }
      if (point.x < 0 || point.x > window.innerWidth) point.vx *= -1;
      if (point.y < 0 || point.y > window.innerHeight) point.vy *= -1;
    }
    for (let i = 0; i < points.length; i += 1) {
      for (let j = i + 1; j < points.length; j += 1) {
        const a = points[i];
        const b = points[j];
        const distance = Math.hypot(a.x - b.x, a.y - b.y);
        if (distance < 145) {
          ctx.strokeStyle = `rgba(40, 231, 255, ${0.22 * (1 - distance / 145)})`;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
    }
    for (const point of points) {
      ctx.fillStyle = "rgba(255, 79, 216, 0.34)";
      ctx.beginPath();
      ctx.arc(point.x, point.y, 1.4, 0, Math.PI * 2);
      ctx.fill();
    }
    requestAnimationFrame(frame);
  }

  resize();
  window.addEventListener("resize", resize);
  frame();
}

refreshStatus();
animateCanvas();
