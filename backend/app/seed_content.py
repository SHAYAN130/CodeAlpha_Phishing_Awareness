"""Initial educational curriculum sourced from the existing PhishAware frontend."""

LESSONS = [
    {
        "slug": "phishing-basics",
        "title": "Phishing: the essentials",
        "category": "fundamentals",
        "difficulty": "beginner",
        "estimated_minutes": 5,
        "summary": "Learn what phishing is and why deceptive messages can feel convincing.",
        "content": (
            "Phishing uses impersonation and social pressure to prompt an unsafe action.\n"
            "Attack attempts can arrive by email, text, voice call, or a fake website.\n"
            "Pause and verify unexpected requests through a separate trusted channel."
        ),
    },
    {
        "slug": "email-signals",
        "title": "Reading suspicious emails",
        "category": "email-safety",
        "difficulty": "beginner",
        "estimated_minutes": 6,
        "summary": "Review sender details, unexpected requests, and pressure tactics.",
        "content": (
            "Check the full sender address, not only the display name.\n"
            "Be careful with unexpected attachments and requests for passwords or codes.\n"
            "Use a known bookmark or official app instead of an unexpected message link."
        ),
    },
    {
        "slug": "sms-smishing",
        "title": "Smishing: phishing by text",
        "category": "mobile-safety",
        "difficulty": "beginner",
        "estimated_minutes": 4,
        "summary": "Spot suspicious delivery, account, and payment messages on your phone.",
        "content": (
            "Smishing is phishing delivered through SMS or a messaging app.\n"
            "Do not reply with private details or one-time verification codes.\n"
            "Check claims in the service's official app or a contact method you already trust."
        ),
    },
    {
        "slug": "fake-websites",
        "title": "Recognizing fake websites",
        "category": "web-safety",
        "difficulty": "intermediate",
        "estimated_minutes": 5,
        "summary": "Learn how look-alike pages and domains can imitate familiar services.",
        "content": (
            "Read the complete domain carefully; small spelling changes can be meaningful.\n"
            "A logo or encrypted connection does not prove a site is genuine.\n"
            "Reach important services from a saved bookmark or by typing a known address."
        ),
    },
    {
        "slug": "social-engineering",
        "title": "Social engineering and urgency",
        "category": "people-and-process",
        "difficulty": "intermediate",
        "estimated_minutes": 5,
        "summary": "Understand how urgency, authority, and familiarity can influence decisions.",
        "content": (
            "A familiar name or personal detail does not prove a request is authentic.\n"
            "Unexpected payment, access, or secrecy requests deserve independent verification.\n"
            "Taking time to check is a security habit, not an inconvenience."
        ),
    },
    {
        "slug": "account-defense",
        "title": "Protecting your accounts",
        "category": "account-security",
        "difficulty": "beginner",
        "estimated_minutes": 4,
        "summary": "Build safer habits with unique passwords and multi-factor authentication.",
        "content": (
            "Use a unique password for each important account.\n"
            "Enable multi-factor authentication where available.\n"
            "Report suspected credential exposure promptly and follow support guidance."
        ),
    },
]

QUIZ_QUESTIONS = [
    {
        "prompt": "An unexpected email says your account will close in 10 minutes. What is the safest first step?",
        "options": ["Click its button immediately", "Check through the service's known app or website", "Reply and ask if it is real", "Forward it to a friend to check"],
        "answer": 1,
        "explanation": "Urgency is a common pressure tactic. Use a known app, bookmark, or contact method to check independently.",
    },
    {
        "prompt": "A message asks you to reply with your password and a one-time code. What should you do?",
        "options": ["Send only the code", "Send the password if there is a company logo", "Do not share either; report the request through a trusted channel", "Ask the sender to promise it is safe"],
        "answer": 2,
        "explanation": "Passwords and verification codes should not be shared in response to a message.",
    },
    {
        "prompt": "What best describes spear phishing?",
        "options": ["A random message sent to many people", "A targeted message tailored to a person or group", "A phone call from a recorded menu", "A normal software update"],
        "answer": 1,
        "explanation": "Spear phishing is targeted and may use personal or workplace details. Verify unusual requests independently.",
    },
    {
        "prompt": "You receive a text about a delivery you were not expecting. What is the safer response?",
        "options": ["Use the message link", "Reply with your address", "Check the company's official app or a saved bookmark", "Forward the text to friends"],
        "answer": 2,
        "explanation": "Smishing uses text messages to prompt unsafe action. Check delivery information using a trusted app or site.",
    },
    {
        "prompt": "A caller claiming to be tech support asks you to install a tool and read out a code. What should you do?",
        "options": ["Follow the steps because they called", "End the call and contact support using a known number", "Share the code but not your password", "Search for a number while staying on the call"],
        "answer": 1,
        "explanation": "End unexpected calls and contact the organization using a trusted number.",
    },
    {
        "prompt": "Which clue can suggest a website is fake?",
        "options": ["It uses familiar colors", "It asks for more sensitive information than the task needs", "It loads quickly", "It has a sign-in form"],
        "answer": 1,
        "explanation": "Unexpected or excessive requests for sensitive information are a warning sign. A familiar design proves little.",
    },
    {
        "prompt": "An email that appears to be from your manager urgently asks for gift cards. What should you do?",
        "options": ["Buy them and send the codes", "Reply to confirm", "Verify through a separate, known contact method", "Ask another employee to buy them"],
        "answer": 2,
        "explanation": "Verify unexpected payment requests using a contact method you already know, not by replying.",
    },
    {
        "prompt": "What does a padlock icon in a browser tell you?",
        "options": ["The website is operated by the real company", "The page is guaranteed to be safe", "The connection is encrypted, but the site may still be untrustworthy", "The website cannot collect information"],
        "answer": 2,
        "explanation": "Encryption protects the connection, but does not prove the site itself is trustworthy.",
    },
    {
        "prompt": "You opened a suspicious link but did not enter information. What is a sensible next step?",
        "options": ["Ignore it in every case", "Close the page and report it through the proper process", "Share the link so others can test it", "Reply to the original message"],
        "answer": 1,
        "explanation": "Close the page and report the incident. Tell IT or security if anything was downloaded or the device behaves unusually.",
    },
    {
        "prompt": "Which habit can reduce the impact of a compromised password?",
        "options": ["Reuse one easy password", "Use unique passwords and enable multi-factor authentication", "Write it in an email draft", "Share it with a coworker"],
        "answer": 1,
        "explanation": "Unique passwords limit reuse across accounts, and multi-factor authentication adds protection.",
    },
]

TRAINING_SCENARIOS = [
    {
        "slug": "email-urgent-account",
        "category": "email-phishing",
        "title": "An unexpected account notice",
        "scenario_text": "A fictional email says an account needs attention immediately and points to an unfamiliar address. It asks for no credentials in this exercise.",
        "options": [{"text": "Open the unfamiliar address immediately"}, {"text": "Check the account using its known app or bookmarked site"}, {"text": "Reply with account details"}],
        "answer": 1,
        "explanation": "Verify unexpected notices through a known route; do not follow unfamiliar links or send private details.",
    },
    {
        "slug": "sms-unexpected-delivery",
        "category": "sms-phishing",
        "title": "A delivery text you did not expect",
        "scenario_text": "A fictional text claims a parcel is delayed and pressures you to act through an unfamiliar link.",
        "options": [{"text": "Use the link in the text"}, {"text": "Reply with personal details"}, {"text": "Check the delivery through the official app or a known contact route"}],
        "answer": 2,
        "explanation": "Unexpected delivery messages are safer to verify in the official app or through a known contact route.",
    },
    {
        "slug": "voice-unexpected-support",
        "category": "voice-phishing",
        "title": "An unexpected support call",
        "scenario_text": "A fictional caller claims to be technical support and requests that you follow unfamiliar instructions.",
        "options": [{"text": "End the call and contact support using a number you already trust"}, {"text": "Follow the caller's instructions because they called"}, {"text": "Ask the caller to send a link"}],
        "answer": 0,
        "explanation": "End unexpected calls and independently contact the organization using a known number.",
    },
    {
        "slug": "qr-poster",
        "category": "qr-phishing",
        "title": "A QR code on a public notice",
        "scenario_text": "A fictional poster asks visitors to scan a QR code to view an update. The destination is not shown before scanning.",
        "options": [{"text": "Scan and enter any requested information"}, {"text": "Use a trusted official website or ask staff for the correct destination"}],
        "answer": 1,
        "explanation": "QR codes can hide their destination. Verify the destination and use a trusted source instead.",
    },
    {
        "slug": "targeted-project-request",
        "category": "spear-phishing",
        "title": "A tailored project request",
        "scenario_text": "A fictional message references a real project name and urgently requests an unusual action.",
        "options": [{"text": "Assume project details prove the sender is genuine"}, {"text": "Verify the request through a separate known work channel"}],
        "answer": 1,
        "explanation": "Accurate context can be copied or learned. Verify unusual requests separately.",
    },
    {
        "slug": "executive-payment-request",
        "category": "whaling",
        "title": "A high-pressure executive request",
        "scenario_text": "A fictional message claiming to be from a senior leader requests an unusual urgent payment and secrecy.",
        "options": [{"text": "Follow the usual approval process and independently verify"}, {"text": "Bypass approval because the sender is senior"}, {"text": "Reply to the message with payment details"}],
        "answer": 0,
        "explanation": "Authority and urgency do not replace payment controls or independent verification.",
    },
    {
        "slug": "clone-document-notice",
        "category": "clone-phishing",
        "title": "A repeated document notification",
        "scenario_text": "A fictional message resembles a routine document notification but arrives unexpectedly from an unfamiliar sender.",
        "options": [{"text": "Open the attachment because it looks familiar"}, {"text": "Verify the file with the sender through a known channel"}, {"text": "Forward it to colleagues to inspect"}],
        "answer": 1,
        "explanation": "A copied style does not establish authenticity. Verify unexpected files with the sender through a trusted route.",
    },
    {
        "slug": "lookalike-login-page",
        "category": "fake-websites",
        "title": "A look-alike sign-in page",
        "scenario_text": "A fictional page resembles a familiar service but has a subtly different web address.",
        "options": [{"text": "Check the complete domain and navigate through a known bookmark"}, {"text": "Trust the logo and page colors"}, {"text": "Enter a real password to test it"}],
        "answer": 0,
        "explanation": "A visual match is not proof of authenticity. Never enter real credentials in a training scenario.",
    },
]

ACHIEVEMENTS = [
    {
        "slug": "first-lesson",
        "name": "First steps",
        "description": "Complete your first published lesson.",
        "criterion": "lessons_completed",
        "threshold": 1,
    },
    {
        "slug": "academy-complete",
        "name": "Academy graduate",
        "description": "Complete all six initial PhishAware lessons.",
        "criterion": "lessons_completed",
        "threshold": 6,
    },
    {
        "slug": "first-quiz",
        "name": "Knowledge check",
        "description": "Complete a published quiz.",
        "criterion": "quizzes_completed",
        "threshold": 1,
    },
]
