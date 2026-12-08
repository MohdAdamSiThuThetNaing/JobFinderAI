const API_BASE = "/api/v1";
const PAGE_SIZE = 25;

const state = {
  token: null,
  user: null,
  view: "overview",
  jobs: { page: 1, total: 0, query: "" },
  users: { page: 1, total: 0, query: "" },
  editingJobId: null,
  noticeTimeout: null,
};

const byId = (id) => document.getElementById(id);
const loginView = byId("login-view");
const appView = byId("app-view");
const loginError = byId("login-error");
const notice = byId("notice");
const jobDialog = byId("job-dialog");

function showLoginError(message) {
  loginError.textContent = message;
  loginError.hidden = false;
}

function clearLoginError() {
  loginError.textContent = "";
  loginError.hidden = true;
}

function showNotice(message, success = false) {
  window.clearTimeout(state.noticeTimeout);
  notice.textContent = message;
  notice.classList.toggle("success", success);
  notice.hidden = false;
  state.noticeTimeout = window.setTimeout(() => {
    notice.hidden = true;
  }, 5000);
}

async function api(path, options = {}) {
  const headers = { Accept: "application/json", ...options.headers };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  if (options.body) headers["Content-Type"] = "application/json";

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (response.status === 401 && state.token) {
    state.token = null;
    state.user = null;
    appView.hidden = true;
    loginView.hidden = false;
    showLoginError("Your session expired. Please sign in again.");
    throw new Error("Your session expired. Please sign in again.");
  }
  if (response.status === 204) return null;

  const body = await response.json();
  if (!response.ok) {
    const detail = typeof body.detail === "string" ? body.detail : "The request could not be completed.";
    throw new Error(detail);
  }
  return body;
}

function setView(view) {
  state.view = view;
  document.querySelectorAll("[data-panel]").forEach((panel) => {
    panel.hidden = panel.dataset.panel !== view;
  });
  document.querySelectorAll(".nav-item[data-view]").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
  byId("page-title").textContent = view === "overview" ? "Overview" : view === "jobs" ? "Job listings" : "User accounts";
}

function makeCell(value, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = value;
  return cell;
}

function addStackedText(cell, primary, secondary) {
  const main = document.createElement("span");
  main.className = "primary-cell";
  main.textContent = primary;
  const sub = document.createElement("span");
  sub.className = "secondary-cell";
  sub.textContent = secondary;
  cell.append(main, sub);
}

function statusPill(active) {
  const badge = document.createElement("span");
  badge.className = `status-pill ${active ? "status-active" : "status-inactive"}`;
  badge.textContent = active ? "Active" : "Inactive";
  return badge;
}

function renderPagination(containerId, page, total, onPageChange) {
  const container = byId(containerId);
  container.replaceChildren();

  const start = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1;
  const end = Math.min(page * PAGE_SIZE, total);
  const label = document.createElement("span");
  label.textContent = `Showing ${start}–${end} of ${total}`;

  const controls = document.createElement("div");
  controls.className = "pagination-controls";
  for (const [text, nextPage, disabled] of [
    ["Previous", page - 1, page <= 1],
    ["Next", page + 1, page * PAGE_SIZE >= total],
  ]) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "page-button";
    button.textContent = text;
    button.disabled = disabled;
    button.addEventListener("click", () => onPageChange(nextPage));
    controls.append(button);
  }
  container.append(label, controls);
}

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value));
}

function formatEmploymentType(value) {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatSalary(job) {
  const format = (amount) => new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 }).format(Number(amount));
  if (job.salary_min == null && job.salary_max == null) return "Not specified";
  if (job.salary_min == null) return `Up to ${format(job.salary_max)}`;
  if (job.salary_max == null) return `From ${format(job.salary_min)}`;
  return `${format(job.salary_min)} – ${format(job.salary_max)}`;
}

function renderJobs(items) {
  const table = byId("jobs-table");
  table.replaceChildren();
  if (items.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.className = "empty-row";
    cell.textContent = "No job listings found.";
    row.append(cell);
    table.append(row);
  }

  items.forEach((job) => {
    const row = document.createElement("tr");
    const role = document.createElement("td");
    addStackedText(role, job.title, job.company);
    const location = makeCell("");
    addStackedText(location, job.location, job.is_remote ? "Remote" : "On-site");
    row.append(role, location, makeCell(formatEmploymentType(job.employment_type)), makeCell(formatSalary(job)));
    const status = document.createElement("td");
    status.append(statusPill(job.is_active));
    row.append(status);

    const actions = document.createElement("td");
    const edit = document.createElement("button");
    edit.type = "button";
    edit.className = "table-action";
    edit.textContent = "Edit";
    edit.addEventListener("click", () => openJobDialog(job));
    actions.append(edit);

    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "table-action";
    toggle.style.marginLeft = "6px";
    toggle.textContent = job.is_active ? "Deactivate" : "Publish";
    toggle.addEventListener("click", () => changeJobStatus(job));
    actions.append(toggle);
    row.append(actions);
    table.append(row);
  });
}

function renderUsers(items) {
  const table = byId("users-table");
  table.replaceChildren();
  if (items.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.className = "empty-row";
    cell.textContent = "No user accounts found.";
    row.append(cell);
    table.append(row);
  }

  items.forEach((user) => {
    const row = document.createElement("tr");
    const identity = document.createElement("td");
    addStackedText(identity, user.full_name, user.email);
    const role = document.createElement("td");
    const rolePill = document.createElement("span");
    rolePill.className = `role-pill ${user.is_admin ? "role-admin" : "role-candidate"}`;
    rolePill.textContent = user.is_admin ? "Administrator" : "Candidate";
    role.append(rolePill);
    row.append(identity, role, makeCell(user.location || "—"), makeCell(formatDate(user.created_at)));
    const status = document.createElement("td");
    status.append(statusPill(user.is_active));
    row.append(status);

    const actions = document.createElement("td");
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "table-action";
    toggle.textContent = user.is_active ? "Disable" : "Enable";
    toggle.disabled = user.id === state.user.id;
    toggle.title = toggle.disabled ? "You cannot disable your own account" : "";
    toggle.addEventListener("click", () => changeUserStatus(user));
    actions.append(toggle);
    row.append(actions);
    table.append(row);
  });
}

async function loadJobs() {
  const params = new URLSearchParams({ page: String(state.jobs.page), page_size: String(PAGE_SIZE) });
  if (state.jobs.query) params.set("q", state.jobs.query);
  const result = await api(`/admin/jobs?${params}`);
  state.jobs.total = result.total;
  renderJobs(result.items);
  byId("stat-jobs").textContent = String(result.total);
  renderPagination("jobs-pagination", result.page, result.total, async (page) => {
    state.jobs.page = page;
    await loadJobs();
  });
}

async function loadUsers() {
  const params = new URLSearchParams({ page: String(state.users.page), page_size: String(PAGE_SIZE) });
  if (state.users.query) params.set("q", state.users.query);
  const result = await api(`/admin/users?${params}`);
  state.users.total = result.total;
  renderUsers(result.items);
  byId("stat-users").textContent = String(result.total);
  renderPagination("users-pagination", result.page, result.total, async (page) => {
    state.users.page = page;
    await loadUsers();
  });
}

function openJobDialog(job = null) {
  state.editingJobId = job?.id ?? null;
  byId("job-dialog-title").textContent = job ? "Edit job listing" : "Add a job";
  byId("save-job-button").textContent = job ? "Save changes" : "Save listing";
  byId("job-title").value = job?.title ?? "";
  byId("job-company").value = job?.company ?? "";
  byId("job-location").value = job?.location ?? "";
  byId("job-type").value = job?.employment_type ?? "full_time";
  byId("job-salary-min").value = job?.salary_min ?? "";
  byId("job-salary-max").value = job?.salary_max ?? "";
  byId("job-description").value = job?.description ?? "";
  byId("job-remote").checked = job?.is_remote ?? false;
  jobDialog.showModal();
}

async function changeJobStatus(job) {
  const action = job.is_active ? "deactivate" : "publish";
  if (!window.confirm(`Are you sure you want to ${action} "${job.title}"?`)) return;
  try {
    await api(`/jobs/${job.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !job.is_active }),
    });
    await loadJobs();
    showNotice(`Job listing ${job.is_active ? "deactivated" : "published"}.`, true);
  } catch (error) {
    showNotice(error.message);
  }
}

async function changeUserStatus(user) {
  const action = user.is_active ? "disable" : "enable";
  if (!window.confirm(`Are you sure you want to ${action} ${user.full_name}'s account?`)) return;
  try {
    await api(`/admin/users/${user.id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !user.is_active }),
    });
    await loadUsers();
    showNotice(`Account ${user.is_active ? "disabled" : "enabled"}.`, true);
  } catch (error) {
    showNotice(error.message);
  }
}

byId("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  clearLoginError();
  const button = event.currentTarget.querySelector('button[type="submit"]');
  button.disabled = true;
  try {
    const form = new FormData(event.currentTarget);
    const session = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: form.get("email"), password: form.get("password") }),
    });
    state.token = session.access_token;
    state.user = session.user;
    await Promise.all([loadJobs(), loadUsers()]);
    byId("account-name").textContent = session.user.full_name;
    byId("login-password").value = "";
    clearLoginError();
    loginView.hidden = true;
    appView.hidden = false;
    setView("overview");
  } catch (error) {
    state.token = null;
    state.user = null;
    showLoginError(
      error.message === "Administrator access required"
        ? "This account does not have administrator access."
        : error.message,
    );
  } finally {
    button.disabled = false;
  }
});

document.querySelectorAll(".nav-item[data-view], [data-view-target]").forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view || button.dataset.viewTarget));
});

byId("logout-button").addEventListener("click", () => {
  state.token = null;
  state.user = null;
  state.jobs = { page: 1, total: 0, query: "" };
  state.users = { page: 1, total: 0, query: "" };
  appView.hidden = true;
  loginView.hidden = false;
  byId("login-password").value = "";
  clearLoginError();
});

byId("add-job-button").addEventListener("click", () => openJobDialog());
byId("close-job-dialog").addEventListener("click", () => jobDialog.close());
byId("cancel-job-dialog").addEventListener("click", () => jobDialog.close());
byId("job-dialog").addEventListener("click", (event) => {
  if (event.target === jobDialog) jobDialog.close();
});

byId("job-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const salaryMin = form.get("salary_min");
  const salaryMax = form.get("salary_max");
  const payload = {
    title: form.get("title"),
    company: form.get("company"),
    location: form.get("location"),
    employment_type: form.get("employment_type"),
    description: form.get("description"),
    salary_min: salaryMin === "" ? null : Number(salaryMin),
    salary_max: salaryMax === "" ? null : Number(salaryMax),
    is_remote: byId("job-remote").checked,
  };
  if (payload.salary_min !== null && payload.salary_max !== null && payload.salary_min > payload.salary_max) {
    showNotice("Minimum salary cannot exceed maximum salary.");
    return;
  }
  const button = byId("save-job-button");
  button.disabled = true;
  try {
    const path = state.editingJobId ? `/jobs/${state.editingJobId}` : "/jobs";
    await api(path, {
      method: state.editingJobId ? "PATCH" : "POST",
      body: JSON.stringify(payload),
    });
    jobDialog.close();
    state.jobs.page = 1;
    await loadJobs();
    showNotice(state.editingJobId ? "Job listing updated." : "Job listing created.", true);
  } catch (error) {
    showNotice(error.message);
  } finally {
    button.disabled = false;
  }
});

byId("job-search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  state.jobs.query = byId("job-query").value.trim();
  state.jobs.page = 1;
  try {
    await loadJobs();
  } catch (error) {
    showNotice(error.message);
  }
});

byId("user-search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  state.users.query = byId("user-query").value.trim();
  state.users.page = 1;
  try {
    await loadUsers();
  } catch (error) {
    showNotice(error.message);
  }
});
