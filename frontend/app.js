"use strict";

const STATUSES = ["todo", "in_progress", "done"];

/* Display labels only. The transition rule itself is never restated here — the
   backend sends each task's legal next steps in allowed_transitions. */
const STATUS_LABELS = {
  todo: "To do",
  in_progress: "In progress",
  done: "Done",
};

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
  const overdue = el("filter-overdue").value;

  if (priority) params.set("priority", priority);
  if (assignee) params.set("assignee", assignee);
  if (overdue) params.set("overdue", overdue);
  parseTags(el("filter-tags").value).forEach((tag) => params.append("tag", tag));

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
  const card = document.createElement("article");
  card.className = "card";
  card.dataset.priority = task.priority;
  card.tabIndex = 0;
  card.setAttribute("role", "button");
  card.setAttribute("aria-label", `Edit ${task.title}`);
  card.addEventListener("click", () => openModal(task));
  card.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openModal(task);
    }
  });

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
  if (task.due_date) meta.append(buildDueChip(task));
  card.append(meta);

  if (task.tags.length > 0) {
    const tagList = document.createElement("ul");
    tagList.className = "card__tags";
    task.tags.forEach((tag) => {
      const item = document.createElement("li");
      item.className = "tag";
      item.textContent = tag;
      tagList.append(item);
    });
    card.append(tagList);
  }

  return card;
}

function parseTags(raw) {
  return raw
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean);
}

/* The chip has three levels. Overdue comes from the server's is_overdue flag,
   which is the same value the ?overdue filter uses, so a badge and a filter can
   never disagree. "Due soon" is presentation only and is deliberately not
   filterable, which is why computing it in the browser is safe. */
function buildDueChip(task) {
  const chip = document.createElement("span");
  chip.className = "chip";

  if (task.is_overdue) {
    chip.classList.add("chip--overdue");
    chip.textContent = `Overdue ${formatDue(task.due_date)}`;
  } else if (daysUntil(task.due_date) <= 2 && task.status !== "done") {
    chip.classList.add("chip--soon");
    chip.textContent = `Due ${formatDue(task.due_date)}`;
  } else {
    chip.textContent = `Due ${formatDue(task.due_date)}`;
  }
  return chip;
}

function daysUntil(isoDate) {
  const target = new Date(`${isoDate}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return Math.round((target - today) / 86400000);
}

function formatDue(isoDate) {
  const days = daysUntil(isoDate);
  if (days === 0) return "today";
  if (days === 1) return "tomorrow";
  if (days === -1) return "since yesterday";
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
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

/* Editing a task offers only its current status and the legal next step the
   server reported; a new task can be created in any status. The list of moves
   comes from the task's allowed_transitions, so the rule stays on the backend. */
function statusOptionsFor(task) {
  if (!task) return STATUSES;
  return [task.status, ...task.allowed_transitions];
}

function renderStatusOptions(task) {
  const select = el("input-status");
  select.replaceChildren();
  statusOptionsFor(task).forEach((status) => {
    const option = document.createElement("option");
    option.value = status;
    option.textContent = STATUS_LABELS[status] || status;
    select.append(option);
  });
}

function openModal(task = null) {
  state.editingId = task ? task.id : null;

  el("modal-title").textContent = task ? "Edit task" : "New task";
  el("input-title").value = task ? task.title : "";
  el("input-description").value = task && task.description ? task.description : "";
  renderStatusOptions(task);
  el("input-status").value = task ? task.status : "todo";
  el("input-priority").value = task ? task.priority : "medium";
  el("input-assignee").value = task && task.assignee ? task.assignee : "";
  el("input-due-date").value = task && task.due_date ? task.due_date : "";
  el("input-tags").value = task ? task.tags.join(", ") : "";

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
    due_date: el("input-due-date").value || null,
    tags: parseTags(el("input-tags").value),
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
el("filter-overdue").addEventListener("change", loadTasks);
el("filter-tags").addEventListener("input", debounce(loadTasks, 250));
el("clear-filters").addEventListener("click", () => {
  el("filter-priority").value = "";
  el("filter-assignee").value = "";
  el("filter-overdue").value = "";
  el("filter-tags").value = "";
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
