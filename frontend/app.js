const CONFIG = window.CHATBOT_CONFIG || {};
const API_BASE_URL =
  CONFIG.apiBaseUrl ||
  (location.hostname === "localhost" || location.hostname === "127.0.0.1"
    ? "http://127.0.0.1:8000"
    : `${location.origin.replace(/\/$/, "")}`);

const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const micButton = document.getElementById("mic-button");
const statusBar = document.getElementById("status-bar");
const ttsToggle = document.getElementById("tts-toggle");
const submitButton = chatForm.querySelector(".primary-button");

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition || null;
const speechSynthesisSupported = "speechSynthesis" in window;

let recognition;
let isListening = false;

function scrollToBottom() {
  chatLog.scrollTo({
    top: chatLog.scrollHeight,
    behavior: "smooth",
  });
}

function addMessage(content, sender = "bot") {
  const bubble = document.createElement("div");
  bubble.className = `message ${sender}`;
  bubble.textContent = content.trim();
  chatLog.appendChild(bubble);
  scrollToBottom();
}

function setStatus(text = "") {
  statusBar.textContent = text;
}

function speak(text) {
  if (!speechSynthesisSupported || !ttsToggle.checked) {
    return;
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "ar-SA";

  const arabicVoice =
    speechSynthesis
      .getVoices()
      .find((voice) => voice.lang && voice.lang.startsWith("ar")) || null;
  if (arabicVoice) {
    utterance.voice = arabicVoice;
  }
  speechSynthesis.cancel();
  speechSynthesis.speak(utterance);
}

function renderSources(sources = []) {
  if (!sources.length) {
    return;
  }
  const { title } = sources[0];
  const metaBubble = document.createElement("div");
  metaBubble.className = "message bot";
  metaBubble.textContent = `المصدر: ${title}`;
  metaBubble.classList.add("source-note");
  chatLog.appendChild(metaBubble);
}

async function sendMessage(rawMessage) {
  const message = rawMessage.trim();
  if (!message) {
    return;
  }

  addMessage(message, "user");
  setStatus("جارٍ البحث عن الإجابة ...");

  submitButton.disabled = true;
  messageInput.disabled = true;

  try {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      throw new Error("تعذر الاتصال بالخادم.");
    }

    const data = await response.json();
    addMessage(data.answer, "bot");
    renderSources(data.sources);
    speak(data.answer);
    if (data.fallback_used) {
      setStatus("لم يتم العثور على إجابة دقيقة، تم عرض الرد الافتراضي.");
    } else {
      setStatus("");
    }
  } catch (error) {
    addMessage("حدث خطأ أثناء جلب الإجابة. حاول مرة أخرى لاحقاً.", "bot");
    setStatus(error.message || "حدث خطأ غير متوقع.");
  } finally {
    submitButton.disabled = false;
    messageInput.disabled = false;
    messageInput.focus();
  }
}

function initSpeechRecognition() {
  if (!SpeechRecognition) {
    micButton.disabled = true;
    micButton.title = "المتصفح لا يدعم التعرف على الصوت";
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "ar-SA";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  recognition.addEventListener("start", () => {
    isListening = true;
    micButton.classList.add("listening");
    setStatus("التسجيل قيد التشغيل... تحدث الآن.");
  });

  recognition.addEventListener("end", () => {
    isListening = false;
    micButton.classList.remove("listening");
    setStatus("");
  });

  recognition.addEventListener("error", (event) => {
    setStatus("تعذر استخدام الميكروفون. تأكد من منح الصلاحيات.");
    console.error("speech error", event);
  });

  recognition.addEventListener("result", (event) => {
    const transcript = Array.from(event.results)
      .map((result) => result[0]?.transcript || "")
      .join(" ")
      .trim();
    if (transcript) {
      messageInput.value = transcript;
      sendMessage(transcript);
    }
  });
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = messageInput.value;
  messageInput.value = "";
  sendMessage(message);
});

if (SpeechRecognition) {
  micButton.addEventListener("click", () => {
    if (!recognition) {
      return;
    }
    if (isListening) {
      recognition.stop();
    } else {
      try {
        recognition.start();
      } catch (err) {
        console.error(err);
      }
    }
  });
}

if (!speechSynthesisSupported) {
  ttsToggle.checked = false;
  ttsToggle.disabled = true;
  setStatus("تم إيقاف الرد الصوتي لأن المتصفح لا يدعمه.");
}

initSpeechRecognition();
addMessage("مرحباً بك! كيف يمكنني مساعدتك اليوم؟", "bot");
