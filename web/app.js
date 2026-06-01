const form = document.querySelector("#check-form");
const submitButton = document.querySelector("#submit-button");
const statusDot = document.querySelector("#status-dot");
const statusText = document.querySelector("#status-text");
const emptyState = document.querySelector("#empty-state");
const result = document.querySelector("#result");

const fields = {
  verdict: document.querySelector("#verdict"),
  confidence: document.querySelector("#confidence"),
  story: document.querySelector("#verified-story"),
  agreed: document.querySelector("#agreed-points"),
  disputed: document.querySelector("#disputed-points"),
  missing: document.querySelector("#missing-context"),
  sources: document.querySelector("#sources"),
};

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const claim = document.querySelector("#claim").value.trim();
  const model = document.querySelector("#model").value.trim();
  const perSourceLimit = Number(document.querySelector("#per-source-limit").value);

  setStatus("loading", "Checking sources and asking Ollama...");
  submitButton.disabled = true;
  emptyState.classList.add("hidden");
  result.classList.add("hidden");

  try {
    const response = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        claim,
        model,
        per_source_limit: perSourceLimit,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.hint ? `${data.error}. ${data.hint}` : data.error);
    }

    renderResult(data);
    setStatus("done", `Saved as fact #${data.id}`);
  } catch (error) {
    setStatus("error", error.message || "Something went wrong");
    emptyState.classList.remove("hidden");
  } finally {
    submitButton.disabled = false;
  }
});

function setStatus(mode, text) {
  statusDot.className = `status-dot ${mode}`;
  statusText.textContent = text;
}

function renderResult(data) {
  fields.verdict.textContent = data.verdict;
  fields.confidence.textContent = `${Math.round(Number(data.confidence) * 100)}%`;
  fields.story.textContent = data.verified_story || "No verified story returned.";

  renderList(fields.agreed, data.agreed_points);
  renderList(fields.disputed, data.disputed_points);
  renderList(fields.missing, data.missing_context);
  renderSources(data.sources_used || []);

  result.classList.remove("hidden");
}

function renderList(node, items) {
  node.replaceChildren();
  const values = items && items.length ? items : ["No items returned."];
  for (const item of values) {
    const li = document.createElement("li");
    li.textContent = item;
    node.append(li);
  }
}

function renderSources(sources) {
  fields.sources.replaceChildren();

  for (const source of sources) {
    const article = document.createElement("article");
    article.className = "source";

    const link = document.createElement("a");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = source.title;

    const meta = document.createElement("div");
    meta.className = "source-meta";
    meta.textContent = [
      source.source,
      source.semantic_relation || "unknown",
      `score ${Number(source.relevance_score).toFixed(2)}`,
      source.has_text ? "article text" : "feed only",
    ].join(" / ");

    if (source.semantic_reason) {
      const reason = document.createElement("p");
      reason.className = "source-reason";
      reason.textContent = source.semantic_reason;
      article.append(link, meta, reason);
    } else {
      article.append(link, meta);
    }
    fields.sources.append(article);
  }
}
