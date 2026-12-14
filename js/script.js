"use strict";

const questions = [
  {
    question: "An unexpected email says your account will close in 10 minutes. What is the safest first step?",
    options: ["Click its button immediately", "Check through the service's known app or website", "Reply and ask if it is real", "Forward it to a friend to check"],
    answer: 1,
    explanation: "Urgency is a common pressure tactic. Use a known app, bookmark, or contact method to check independently."
  },
  {
    question: "A message asks you to reply with your password and a one-time code. What should you do?",
    options: ["Send only the code", "Send the password if there is a company logo", "Do not share either; report the request through a trusted channel", "Ask the sender to promise it is safe"],
    answer: 2,
    explanation: "Passwords and verification codes should not be shared in response to a message. Report suspicious requests using your organization's process."
  },
  {
    question: "What best describes spear phishing?",
    options: ["A random message sent to many people", "A targeted message tailored to a person or group", "A phone call from a recorded menu", "A normal software update"],
    answer: 1,
    explanation: "Spear phishing is targeted and may use personal or workplace details. Verify unusual requests even when they seem personal."
  },
  {
    question: "You receive a text about a delivery you were not expecting. What is the safer response?",
    options: ["Use the link because it names a delivery company", "Reply with your address", "Check the company's official app or a saved bookmark", "Forward the text to friends"],
    answer: 2,
    explanation: "SMS phishing, or smishing, uses text messages to prompt unsafe action. Check delivery information using a trusted app or site."
  },
  {
    question: "A caller claims to be tech support and asks you to install a tool and read out a code. What should you do?",
    options: ["Follow the steps because they called", "End the call and contact support using a known number", "Share the code but not your password", "Search for a number while staying on the call"],
    answer: 1,
    explanation: "Voice phishing uses calls to pressure people. End an unexpected call and contact the organization using a trusted number."
  },
  {
    question: "Which clue can suggest a website is fake?",
    options: ["It uses familiar colors", "It asks for more sensitive information than the task needs", "It loads quickly", "It has a sign-in form"],
    answer: 1,
    explanation: "Unexpected or excessive requests for sensitive information are a warning sign. A familiar design alone does not prove a site is genuine."
  },
  {
    question: "An email that appears to be from your manager urgently asks for gift cards. What should you do?",
    options: ["Buy them and send the codes", "Reply to the email to confirm", "Verify through a separate, known contact method", "Ask another employee to buy them"],
    answer: 2,
    explanation: "Verify unexpected payment requests out of band, using a contact method you already know—not by replying to the message."
  },
  {
    question: "What does a padlock icon in a browser tell you?",
    options: ["The website is operated by the real company", "The page is guaranteed to be safe", "The connection is encrypted, but the site may still be untrustworthy", "The website cannot collect information"],
    answer: 2,
    explanation: "Encryption protects the connection, but scammers can also use encrypted websites. Check the domain and how you reached the page."
  },
  {
    question: "You opened a suspicious link but did not enter any information. What is a sensible next step?",
    options: ["Ignore it in every case", "Close the page and report it through the proper process", "Share the link so others can test it", "Reply to the original message"],
    answer: 1,
    explanation: "Close the page and report the incident. If anything was downloaded or the device behaves unusually, tell IT or security promptly."
  },
  {
    question: "Which habit can reduce the impact of a compromised password?",
    options: ["Reuse one easy password", "Use unique passwords and enable multi-factor authentication", "Write your password in an email draft", "Share it with a trusted coworker"],
    answer: 1,
    explanation: "Unique passwords limit reuse across accounts, and multi-factor authentication adds another layer of protection."
  }
];

const quizContent = document.querySelector("#quiz-content");
const quizCounter = document.querySelector("#quiz-counter");
const quizProgress = document.querySelector("#quiz-progress");
const progressFill = document.querySelector("#quiz-progress-fill");
const quizControls = document.querySelector("#quiz-controls");
const checkButton = document.querySelector("#check-answer");
const resultPanel = document.querySelector("#quiz-result");
const startButton = document.querySelector("#start-quiz");
const quizApp = document.querySelector("#quiz-app");
const menuToggle = document.querySelector(".menu-toggle");
const navigation = document.querySelector("#primary-navigation");

let currentQuestion = 0;
let selectedAnswer = null;
let answerChecked = false;
let score = 0;
const answers = [];

function renderQuestion() {
  const item = questions[currentQuestion];
  selectedAnswer = null;
  answerChecked = false;
  quizCounter.textContent = `Question ${currentQuestion + 1} of ${questions.length}`;
  quizProgress.setAttribute("aria-valuenow", String(currentQuestion));
  progressFill.style.width = `${(currentQuestion / questions.length) * 100}%`;
  checkButton.disabled = true;
  checkButton.innerHTML = 'Check answer <span aria-hidden="true">&rarr;</span>';

  const heading = document.createElement("h3");
  heading.className = "quiz-question";
  heading.id = "question-text";
  heading.textContent = item.question;

  const answerList = document.createElement("div");
  answerList.className = "answer-list";
  answerList.setAttribute("role", "group");
  answerList.setAttribute("aria-labelledby", heading.id);

  item.options.forEach((text, index) => {
    const option = document.createElement("button");
    option.className = "answer-option";
    option.type = "button";
    option.setAttribute("aria-pressed", "false");

    const letter = document.createElement("span");
    letter.className = "answer-letter";
    letter.setAttribute("aria-hidden", "true");
    letter.textContent = String.fromCharCode(65 + index);

    const label = document.createElement("span");
    label.textContent = text;
    option.append(letter, label);
    option.addEventListener("click", () => selectAnswer(index));
    answerList.append(option);
  });

  const feedback = document.createElement("div");
  feedback.className = "answer-feedback";
  feedback.id = "answer-feedback";
  feedback.hidden = true;
  feedback.setAttribute("role", "status");

  quizContent.replaceChildren(heading, answerList, feedback);
}

function selectAnswer(index) {
  if (answerChecked) return;
  selectedAnswer = index;
  quizContent.querySelectorAll(".answer-option").forEach((option, optionIndex) => {
    const selected = optionIndex === index;
    option.classList.toggle("selected", selected);
    option.setAttribute("aria-pressed", String(selected));
  });
  checkButton.disabled = false;
}

function showAnswer() {
  const item = questions[currentQuestion];
  answerChecked = true;
  const correct = selectedAnswer === item.answer;
  if (correct) score += 1;
  answers.push({ correct });

  quizContent.querySelectorAll(".answer-option").forEach((option, index) => {
    option.disabled = true;
    if (index === item.answer) option.classList.add("correct-answer");
    if (index === selectedAnswer && !correct) option.classList.add("wrong-answer");
  });

  const feedback = quizContent.querySelector("#answer-feedback");
  const title = document.createElement("strong");
  title.textContent = correct ? "Correct!" : "Not quite. Here's why:";
  feedback.replaceChildren(title, document.createTextNode(item.explanation));
  feedback.hidden = false;

  checkButton.innerHTML = currentQuestion === questions.length - 1
    ? 'Show final results <span aria-hidden="true">&rarr;</span>'
    : 'Next question <span aria-hidden="true">&rarr;</span>';
}

function showResults() {
  const percentage = Math.round((score / questions.length) * 100);
  const headingText = percentage === 100
    ? "Excellent awareness!"
    : percentage >= 70
      ? "Great work. Keep it up!"
      : "Good start. Keep practicing!";

  quizCounter.textContent = "Quiz complete";
  quizProgress.setAttribute("aria-valuenow", String(questions.length));
  progressFill.style.width = "100%";
  quizContent.hidden = true;
  quizControls.hidden = true;

  const scoreBadge = document.createElement("div");
  scoreBadge.className = "result-score";
  scoreBadge.setAttribute("aria-label", `You scored ${score} out of ${questions.length}`);
  const scoreText = document.createElement("span");
  scoreText.textContent = `${score}/${questions.length}`;
  const percentageText = document.createElement("small");
  percentageText.textContent = `${percentage}% correct`;
  scoreBadge.append(scoreText, percentageText);

  const heading = document.createElement("h3");
  heading.textContent = headingText;
  const summary = document.createElement("p");
  summary.textContent = "Review your answers below, then try again to reinforce what you learned.";
  const review = document.createElement("ol");
  review.className = "review-list";

  answers.forEach((answer, index) => {
    const row = document.createElement("li");
    const questionText = document.createElement("span");
    questionText.textContent = `${index + 1}. ${questions[index].question}`;
    const status = document.createElement("span");
    status.className = answer.correct ? "review-correct" : "review-incorrect";
    status.textContent = answer.correct ? "Correct" : "Review";
    row.append(questionText, status);
    review.append(row);
  });

  const restart = document.createElement("button");
  restart.className = "button button-primary restart-button";
  restart.type = "button";
  restart.textContent = "Restart quiz";
  restart.addEventListener("click", restartQuiz);

  resultPanel.replaceChildren(scoreBadge, heading, summary, review, restart);
  resultPanel.hidden = false;
  resultPanel.focus({ preventScroll: true });
}

function restartQuiz() {
  currentQuestion = 0;
  selectedAnswer = null;
  answerChecked = false;
  score = 0;
  answers.length = 0;
  quizContent.hidden = false;
  quizControls.hidden = false;
  resultPanel.hidden = true;
  resultPanel.replaceChildren();
  renderQuestion();
}

checkButton.addEventListener("click", () => {
  if (selectedAnswer === null) return;
  if (!answerChecked) {
    showAnswer();
    return;
  }
  if (currentQuestion === questions.length - 1) {
    showResults();
    return;
  }
  currentQuestion += 1;
  renderQuestion();
});

startButton.addEventListener("click", () => {
  startButton.hidden = true;
  quizApp.hidden = false;
  quizApp.querySelector(".answer-option").focus();
});

menuToggle.addEventListener("click", () => {
  const open = menuToggle.getAttribute("aria-expanded") === "true";
  menuToggle.setAttribute("aria-expanded", String(!open));
  menuToggle.setAttribute("aria-label", open ? "Open navigation" : "Close navigation");
  navigation.classList.toggle("is-open", !open);
});

navigation.addEventListener("click", (event) => {
  if (event.target.closest("a")) {
    menuToggle.setAttribute("aria-expanded", "false");
    menuToggle.setAttribute("aria-label", "Open navigation");
    navigation.classList.remove("is-open");
  }
});

document.querySelector("#current-year").textContent = String(new Date().getFullYear());
renderQuestion();
