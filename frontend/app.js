"use strict";

const STATUSES = ["todo", "in_progress", "done"];

const el = (id) => document.getElementById(id);

const state = {
  tasks: [],
  editingId: null,
};

/* ---------- API ---------- */

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (response.status === 204) return null;

  const body = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(describeError(response.status, body));
  }
  return body;
}

function describeError(status, body) {
  if (status === 422 && body && Array.isArray(body.detail)) {
    return body.detail
      .map((issue) => {
        const field = issue.loc.filter((part) => part !== "body").join(".");
        return field ? `${field}: ${issue.msg}` : issue.msg;
      })
      .join("; ");
  }
  if (body && typeof body.detail === "string") return body.detail;
  return `Request failed with status ${status}`;
}

/* ---------- Loading and rendering ---------- */

function activeFilters() {
  const params = new URLSearchParams();
  const priority = el("filter-priority").value;
  const assignee = el("filter-assignee").value.trim();

  if (priority) params.set("priority", priority);
  if (assignee) params.set("assignee", assignee);

  return params;
}

async function loadTasks() {
  const params = activeFilters();
  const query = params.toString();

  try {
    state.tasks = await request(`/api/tasks${query ? `?${query}` : ""}`);
    hideBanner();
  } catch (error) {
    showBanner(error.message);
    state.tasks = [];
  }
  render();
}

function render() {
  STATUSES.forEach((status) => {
    const container = document.querySelector(`[data-cards="${status}"]`);
    const tasks = state.tasks.filter((task) => task.status === status);

    container.replaceChildren();
    document.querySelector(`[data-count="${status}"]`).textContent = tasks.length;

    if (tasks.length === 0) {
      const empty = document.createElement("p");
      empty.className = "column__empty";
      empty.textContent = "Nothing here yet.";
      container.append(empty);
      return;
    }

    tasks.forEach((task) => container.append(buildCard(task)));
  });

  el("counts").textContent = `${state.tasks.length} task${
    state.tasks.length === 1 ? "" : "s"
  } shown`;
}

function buildCard(task) {
  const card = document.createElement("button");
  card.className = "card";
  card.type = "button";
  card.dataset.priority = task.priority;
  card.addEventListener("click", () => openModal(task));

  const title = document.createElement("h3");
  title.className = "card__title";
  title.textContent = task.title;
  card.append(title);

  if (task.description) {
    const description = document.createElement("p");
    description.className = "card__description";
    description.textContent = task.description;
    card.append(description);
  }

  const meta = document.createElement("div");
  meta.className = "card__meta";
  meta.append(textSpan(task.priority.toUpperCase()));
  if (task.assignee) meta.append(textSpan(task.assignee));
  card.append(meta);

  return card;
}

function textSpan(text) {
  const span = document.createElement("span");
  span.textContent = text;
  return span;
}

/* ---------- Banner ---------- */

function showBanner(message) {
  const banner = el("banner");
  banner.textContent = message;
  banner.hidden = false;
}

function hideBanner() {
  el("banner").hidden = true;
}

/* ---------- Modal ---------- */

function openModal(task = null) {
  state.editingId = task ? task.id : null;

  el("modal-title").textContent = task ? "Edit task" : "New task";
  el("input-title").value = task ? task.title : "";
  el("input-description").value = task && task.description ? task.description : "";
  el("input-status").value = task ? task.status : "todo";
  el("input-priority").value = task ? task.priority : "medium";
  el("input-assignee").value = task && task.assignee ? task.assignee : "";

  el("delete-task").hidden = task === null;
  hideModalError();
  el("overlay").hidden = false;
  el("input-title").focus();
}

function closeModal() {
  el("overlay").hidden = true;
  state.editingId = null;
}

function showModalError(message) {
  const error = el("modal-error");
  error.textContent = message;
  error.hidden = false;
}

function hideModalError() {
  el("modal-error").hidden = true;
}

function collectPayload() {
  return {
    title: el("input-title").value,
    description: el("input-description").value.trim() || null,
    status: el("input-status").value,
    priority: el("input-priority").value,
    assignee: el("input-assignee").value.trim() || null,
  };
}

async function saveTask() {
  const payload = collectPayload();

  try {
    if (state.editingId === null) {
      await request("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
    } else {
      await request(`/api/tasks/${state.editingId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    }
    closeModal();
    await loadTasks();
  } catch (error) {
    showModalError(error.message);
  }
}

async function deleteTask() {
  if (state.editingId === null) return;

  try {
    await request(`/api/tasks/${state.editingId}`, { method: "DELETE" });
    closeModal();
    await loadTasks();
  } catch (error) {
    showModalError(error.message);
  }
}

/* ---------- Wiring ---------- */

el("new-task").addEventListener("click", () => openModal());
el("save-task").addEventListener("click", saveTask);
el("cancel-task").addEventListener("click", closeModal);
el("delete-task").addEventListener("click", deleteTask);

el("filter-priority").addEventListener("change", loadTasks);
el("filter-assignee").addEventListener("input", debounce(loadTasks, 250));
el("clear-filters").addEventListener("click", () => {
  el("filter-priority").value = "";
  el("filter-assignee").value = "";
  loadTasks();
});

el("overlay").addEventListener("click", (event) => {
  if (event.target === el("overlay")) closeModal();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !el("overlay").hidden) closeModal();
});

function debounce(fn, delay) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

loadTasks();
