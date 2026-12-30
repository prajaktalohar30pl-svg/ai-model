const state = {
  messages: [],
  busy: false,
  toastTimer: null
};

const subjectStyles = [
  { className: "blue", icon: "Py" },
  { className: "pink", icon: "OS" },
  { className: "green", icon: "DB" },
  { className: "gold", icon: "Ja" },
  { className: "teal", icon: "↔" }
];

const views = {
  dashboard: "Dashboard",
  assistant: "AI assistant",
  notes: "Notes generator",
  quiz: "Quiz generator"
};

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("today-label").textContent = new Intl.DateTimeFormat(
    undefined,
    { weekday: "short", month: "short", day: "numeric" }
  ).format(new Date());
  document.querySelectorAll("[data-view]").forEach((button) => {
    button.addEventListener("click", () => showView(button.dataset.view));
  });
  document.querySelectorAll("[data-open-view]").forEach((button) => {
    button.addEventListener("click", () => showView(button.dataset.openView));
  });
  document.getElementById("mobile-menu").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });
  document.getElementById("chat-form").addEventListener("submit", sendChat);
  document.getElementById("clear-chat").addEventListener("click", clearChat);
  document.getElementById("notes-form").addEventListener("submit", generateNotes);
  document.getElementById("quiz-form").addEventListener("submit", generateQuiz);
  document.querySelectorAll("#chat-suggestions button").forEach((button) => {
    button.addEventListener("click", () => {
      document.getElementById("chat-input").value = button.textContent;
      document.getElementById("chat-input").focus();
    });
  });
  loadDashboard();
});

function showView(name) {
  if (!views[name]) return;
  document.querySelectorAll(".view").forEach((view) => view.classList.remove("active"));
  document.getElementById(`view-${name}`).classList.add("active");
  document.querySelectorAll(".nav-link").forEach((link) => {
    link.classList.toggle("active", link.dataset.view === name);
  });
  document.getElementById("breadcrumb-current").textContent = views[name];
  document.getElementById("sidebar").classList.remove("open");
}

async function loadDashboard() {
  try {
    const [student, subjects] = await Promise.all([
      apiRequest("/api/student"),
      apiRequest("/api/subjects")
    ]);
    document.getElementById("welcome-name").textContent = student.name.split(" ")[0];
    document.getElementById("sidebar-name").textContent = student.name;
    document.getElementById("sidebar-program").textContent = `${student.program} · ${student.year}`;
    document.getElementById("sidebar-avatar").textContent = student.avatar_initials;
    document.getElementById("streak-days").textContent = student.study_streak_days;
    renderSubjects(subjects);
  } catch (error) {
    showToast(error.message);
    document.getElementById("subject-count").textContent = "Subjects unavailable";
  }
}

function renderSubjects(subjects) {
  const grid = document.getElementById("subject-grid");
  grid.replaceChildren();
  document.getElementById("subject-count").textContent = `${subjects.length} subjects`;
  subjects.forEach((subject, index) => {
    const style = subjectStyles[index % subjectStyles.length];
    const card = document.createElement("article");
    card.className = "card subject-card";
    const top = document.createElement("div");
    top.className = "subject-top";
    const icon = document.createElement("span");
    icon.className = `subject-icon ${style.className}`;
    icon.textContent = style.icon;
    const more = document.createElement("span");
    more.className = "more";
    more.textContent = "···";
    top.append(icon, more);

    const title = document.createElement("h3");
    title.textContent = subject.name;
    const description = document.createElement("p");
    description.textContent = subject.description;
    const tags = document.createElement("div");
    tags.className = "topic-tags";
    subject.topics.forEach((topic) => {
      const tag = document.createElement("span");
      tag.textContent = topic;
      tags.append(tag);
    });
    const ask = document.createElement("button");
    ask.className = "subject-ask";
    ask.textContent = "Ask AI about this →";
    ask.addEventListener("click", () => {
      showView("assistant");
      document.getElementById("chat-input").value = `Help me understand ${subject.name}: `;
      document.getElementById("chat-input").focus();
    });
    card.append(top, title, description, tags, ask);
    grid.append(card);
  });
}

async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", ...options.headers }
    });
  } catch {
    throw new Error("Can't reach the study server. Check that the backend is running and try again.");
  }

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("The server returned an unexpected response. Please try again.");
  }
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "Please check your request and try again.";
    if (response.status === 429) throw new Error(detail);
    if (response.status === 413) throw new Error(detail);
    if (response.status === 422) throw new Error("Please enter a valid topic or question.");
    if (response.status >= 500) throw new Error(detail || "The study service is having trouble. Please try again.");
    throw new Error(detail);
  }
  return data;
}

async function sendChat(event) {
  event.preventDefault();
  if (state.busy) return;
  const input = document.getElementById("chat-input");
  const question = input.value.trim();
  if (!question) return;
  input.value = "";
  state.messages.push({ role: "user", content: question });
  appendMessage("user", question);
  setChatBusy(true);
  const loading = appendLoadingMessage();
  try {
    const result = await apiRequest("/api/chat", {
      method: "POST",
      body: JSON.stringify({ messages: state.messages.slice(-12) })
    });
    state.messages.push({ role: "assistant", content: result.answer });
    loading.remove();
    appendMessage("assistant", result.answer);
  } catch (error) {
    loading.remove();
    appendMessage("assistant", error.message);
    showToast(error.message);
  } finally {
    setChatBusy(false);
  }
}

function appendMessage(role, text) {
  const row = document.createElement("div");
  row.className = `message-row ${role === "user" ? "user-row" : "assistant-row"}`;
  if (role === "assistant") {
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "✳";
    row.append(avatar);
  }
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.textContent = text;
  row.append(bubble);
  const messages = document.getElementById("chat-messages");
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
  return row;
}

function appendLoadingMessage() {
  const row = document.createElement("div");
  row.className = "message-row assistant-row";
  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = "✳";
  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.setAttribute("aria-label", "AI is thinking");
  const dots = document.createElement("span");
  dots.className = "loading-dots";
  dots.innerHTML = "<i></i><i></i><i></i>";
  bubble.append(dots);
  row.append(avatar, bubble);
  document.getElementById("chat-messages").append(row);
  row.scrollIntoView({ block: "nearest" });
  return row;
}

function setChatBusy(busy) {
  state.busy = busy;
  document.getElementById("send-chat").disabled = busy;
  document.getElementById("chat-input").disabled = busy;
}

function clearChat() {
  if (state.busy) return;
  state.messages = [];
  const container = document.getElementById("chat-messages");
  container.replaceChildren();
  const welcome = document.createElement("div");
  welcome.className = "message-row assistant-row";
  welcome.innerHTML = '<div class="message-avatar">✳</div><div class="message-bubble"><strong>Hi there! 👋</strong><br>What are you studying today? Ask me to explain a concept, work through an example, or help you get unstuck.</div>';
  container.append(welcome);
}

async function generateNotes(event) {
  event.preventDefault();
  const topic = document.getElementById("notes-topic").value.trim();
  if (!topic) return;
  const button = document.getElementById("notes-submit");
  button.disabled = true;
  button.textContent = "Creating your notes…";
  showResultLoading("notes-result");
  try {
    const result = await apiRequest("/api/generate-notes", {
      method: "POST",
      body: JSON.stringify({ topic })
    });
    const container = document.getElementById("notes-result");
    container.replaceChildren();
    const heading = document.createElement("h2");
    heading.className = "result-title";
    heading.textContent = result.topic;
    const content = document.createElement("div");
    content.className = "result-text";
    content.textContent = result.notes;
    const disclaimer = document.createElement("p");
    disclaimer.className = "disclaimer result-disclaimer";
    disclaimer.textContent = result.disclaimer;
    container.append(heading, content, disclaimer);
  } catch (error) {
    showResultError("notes-result", error.message);
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "✦ Generate study notes";
  }
}

async function generateQuiz(event) {
  event.preventDefault();
  const topic = document.getElementById("quiz-topic").value.trim();
  if (!topic) return;
  const button = document.getElementById("quiz-submit");
  button.disabled = true;
  button.textContent = "Building your quiz…";
  showResultLoading("quiz-result");
  try {
    const result = await apiRequest("/api/generate-quiz", {
      method: "POST",
      body: JSON.stringify({
        topic,
        question_count: Number(document.getElementById("question-count").value)
      })
    });
    renderQuiz(result);
  } catch (error) {
    showResultError("quiz-result", error.message);
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.textContent = "✦ Create my quiz";
  }
}

function renderQuiz(result) {
  const container = document.getElementById("quiz-result");
  container.replaceChildren();
  const heading = document.createElement("h2");
  heading.className = "result-title";
  heading.textContent = `Practice: ${result.topic}`;
  container.append(heading);
  result.questions.forEach((question, index) => {
    const item = document.createElement("section");
    item.className = "quiz-item";
    const title = document.createElement("h3");
    title.textContent = `${index + 1}. ${question.question}`;
    item.append(title);
    const explanation = document.createElement("p");
    explanation.className = "quiz-explanation";
    explanation.hidden = true;
    explanation.textContent = `Answer: ${question.correct_answer}. ${question.explanation}`;
    question.options.forEach((option) => {
      const choice = document.createElement("button");
      choice.className = "quiz-option";
      choice.textContent = option;
      choice.addEventListener("click", () => {
        item.querySelectorAll(".quiz-option").forEach((button) => {
          button.disabled = true;
          if (button.textContent === question.correct_answer) button.classList.add("correct");
        });
        if (option !== question.correct_answer) choice.classList.add("incorrect");
        explanation.hidden = false;
      });
      item.append(choice);
    });
    item.append(explanation);
    container.append(item);
  });
  const disclaimer = document.createElement("p");
  disclaimer.className = "disclaimer result-disclaimer";
  disclaimer.textContent = result.disclaimer;
  container.append(disclaimer);
}

function showResultLoading(id) {
  const container = document.getElementById(id);
  container.replaceChildren();
  const loading = document.createElement("div");
  loading.className = "empty-result";
  loading.innerHTML = '<span class="loading-dots"><i></i><i></i><i></i></span><strong>Working on it…</strong><p>This can take a few seconds.</p>';
  container.append(loading);
}

function showResultError(id, message) {
  const container = document.getElementById(id);
  container.replaceChildren();
  const result = document.createElement("div");
  result.className = "empty-result";
  const title = document.createElement("strong");
  title.textContent = "We couldn't complete that";
  const details = document.createElement("p");
  details.textContent = message;
  result.append(title, details);
  container.append(result);
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 5000);
}
