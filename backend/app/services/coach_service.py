"""AI-Powered Personal Learning Coach service: Gemini generation + deterministic scoring & fallback."""
import re
from collections import defaultdict
from typing import Dict, List, Optional, Tuple
from pydantic import ValidationError
from ..schemas import GeneratedQuiz, GeneratedStudyPlan, QuizQuestion, StudyStep
from .course_service import recommend_course
from .gemini_service import AIUnavailable, call_gemini_json

PRESETS = [
    {
        "id": "python-dsa",
        "title": "Python & Data Structures",
        "description": "Arrays, recursion, trees, dynamic programming, and graph traversal.",
        "topics": ["Arrays & Hashing", "Recursion & Trees", "Dynamic Programming", "Graphs & BFS/DFS"],
    },
    {
        "id": "ml-fundamentals",
        "title": "Machine Learning Fundamentals",
        "description": "Supervised learning, regularization, evaluation metrics, and neural nets.",
        "topics": ["Supervised Learning", "Bias-Variance & Regularization", "Evaluation Metrics", "Neural Networks"],
    },
    {
        "id": "react-ts",
        "title": "React & TypeScript",
        "description": "Hooks, rendering performance, TypeScript type system, and async state.",
        "topics": ["Hooks & State", "Rendering & Performance", "TypeScript Types", "Async & Data Fetching"],
    },
    {
        "id": "system-design",
        "title": "System Design & Databases",
        "description": "Caching, SQL indexing, load balancing, and distributed consistency.",
        "topics": ["Caching & CDNs", "Database Indexing & SQL", "Load Balancing & Scaling", "Consistency & Queues"],
    },
]

CURATED_BANKS: Dict[str, List[dict]] = {
    "python-dsa": [
        {
            "topic": "Arrays & Hashing",
            "difficulty": "intermediate",
            "question": "What is the average time complexity of looking up a key in a Python dict?",
            "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
            "correct_index": 0,
            "explanation": "Python dicts use open-addressing hash tables, giving O(1) average lookup.",
        },
        {
            "topic": "Arrays & Hashing",
            "difficulty": "intermediate",
            "question": "Which technique finds a contiguous subarray with a target sum in O(n) time when negative numbers exist?",
            "options": ["Two pointers only", "Prefix sum + hash map", "Binary search on array", "Bubble sort"],
            "correct_index": 1,
            "explanation": "With negative numbers, sliding window fails; prefix sums stored in a hash map work in O(n).",
        },
        {
            "topic": "Recursion & Trees",
            "difficulty": "intermediate",
            "question": "Which tree traversal visits a Binary Search Tree's nodes in sorted ascending order?",
            "options": ["Pre-order", "In-order", "Post-order", "Level-order"],
            "correct_index": 1,
            "explanation": "In-order traversal (Left -> Root -> Right) visits BST keys in ascending order.",
        },
        {
            "topic": "Recursion & Trees",
            "difficulty": "intermediate",
            "question": "What is the space complexity of recursive DFS on a balanced binary tree of N nodes?",
            "options": ["O(1)", "O(log N)", "O(N)", "O(N log N)"],
            "correct_index": 1,
            "explanation": "The call stack depth equals the tree height, which is O(log N) for a balanced binary tree.",
        },
        {
            "topic": "Dynamic Programming",
            "difficulty": "intermediate",
            "question": "What two properties must a problem have to be solved with Dynamic Programming?",
            "options": [
                "Sorted input and O(1) space",
                "Optimal substructure and overlapping subproblems",
                "Greedy choice and unique elements",
                "Directed acyclic graph and unit weights",
            ],
            "correct_index": 1,
            "explanation": "DP applies when optimal solutions build on optimal sub-solutions and subproblems repeat.",
        },
        {
            "topic": "Dynamic Programming",
            "difficulty": "advanced",
            "question": "In 0/1 Knapsack with 1D space optimization, why must we iterate capacity backwards?",
            "options": [
                "To sort items by weight",
                "To avoid reusing the same item multiple times in one state",
                "To make the loop run in O(log W)",
                "To prevent integer overflow",
            ],
            "correct_index": 1,
            "explanation": "Iterating capacity from W down to w ensures each item is considered at most once (0/1).",
        },
        {
            "topic": "Graphs & BFS/DFS",
            "difficulty": "intermediate",
            "question": "Which algorithm guarantees the shortest path in an unweighted graph?",
            "options": ["Depth-First Search (DFS)", "Breadth-First Search (BFS)", "Topological Sort", "Union-Find"],
            "correct_index": 1,
            "explanation": "BFS explores vertices layer by layer in distance order, guaranteeing shortest unweighted paths.",
        },
        {
            "topic": "Graphs & BFS/DFS",
            "difficulty": "intermediate",
            "question": "Kahn's algorithm for topological sorting uses which data structure to track zero-indegree nodes?",
            "options": ["Priority queue or queue", "Binary search tree", "Min-heap of edge weights", "Adjacency matrix only"],
            "correct_index": 0,
            "explanation": "Kahn's algorithm repeatedly pops nodes with in-degree 0 from a queue and decrements neighbors.",
        },
    ],
    "ml-fundamentals": [
        {
            "topic": "Supervised Learning",
            "difficulty": "beginner",
            "question": "Which loss function is standard for binary classification with logistic regression?",
            "options": ["Mean Squared Error", "Binary Cross-Entropy (Log Loss)", "Hinge Loss only", "R-squared"],
            "correct_index": 1,
            "explanation": "Binary cross-entropy measures divergence between predicted probabilities and true 0/1 labels.",
        },
        {
            "topic": "Supervised Learning",
            "difficulty": "intermediate",
            "question": "Why are tree-based models like Random Forests invariant to monotonic feature scaling?",
            "options": [
                "They use L2 normalization internally",
                "Splits depend only on relative ordering of feature thresholds",
                "They project features via PCA",
                "They optimize with Adam",
            ],
            "correct_index": 1,
            "explanation": "Decision trees split on inequalities (x <= t), which preserve order under monotonic scaling.",
        },
        {
            "topic": "Bias-Variance & Regularization",
            "difficulty": "intermediate",
            "question": "A model has 99% training accuracy and 62% validation accuracy. What is the primary issue?",
            "options": ["High bias (underfitting)", "High variance (overfitting)", "Data leakage in test set", "Learning rate too small"],
            "correct_index": 1,
            "explanation": "A large gap between training and validation performance indicates high variance / overfitting.",
        },
        {
            "topic": "Bias-Variance & Regularization",
            "difficulty": "intermediate",
            "question": "Which regularization penalty tends to produce sparse weights (exact zeros) for feature selection?",
            "options": ["L2 (Ridge)", "L1 (Lasso)", "Batch Normalization", "Early stopping"],
            "correct_index": 1,
            "explanation": "The L1 penalty's diamond constraint geometry pushes irrelevant feature weights to exactly zero.",
        },
        {
            "topic": "Evaluation Metrics",
            "difficulty": "intermediate",
            "question": "For a fraud-detection dataset where 0.5% of transactions are fraud, which metric is most informative?",
            "options": ["Raw Accuracy", "Precision-Recall AUC / F1", "Mean Absolute Error", "Training loss"],
            "correct_index": 1,
            "explanation": "Accuracy is misleading on imbalanced classes; Precision-Recall / F1 focuses on the rare positive class.",
        },
        {
            "topic": "Evaluation Metrics",
            "difficulty": "intermediate",
            "question": "What does Recall measure in a binary classifier?",
            "options": ["TP / (TP + FP)", "TP / (TP + FN)", "TN / (TN + FP)", "(TP + TN) / Total"],
            "correct_index": 1,
            "explanation": "Recall (sensitivity) is the fraction of actual positives correctly identified: TP / (TP + FN).",
        },
        {
            "topic": "Neural Networks",
            "difficulty": "intermediate",
            "question": "Why are non-linear activation functions like ReLU needed between dense layers?",
            "options": [
                "To reduce GPU memory usage",
                "Without them, stacked linear layers collapse into a single linear transformation",
                "To normalize batch statistics",
                "To replace backpropagation",
            ],
            "correct_index": 1,
            "explanation": "Compositions of linear maps are linear; non-linearities enable universal function approximation.",
        },
        {
            "topic": "Neural Networks",
            "difficulty": "advanced",
            "question": "What problem do residual (skip) connections in ResNets primarily solve?",
            "options": [
                "Tokenization overhead",
                "Vanishing gradients and degradation in very deep networks",
                "Class imbalance",
                "Lack of labeled data",
            ],
            "correct_index": 1,
            "explanation": "Skip connections allow gradients to flow directly through identity paths during backpropagation.",
        },
    ],
    "react-ts": [
        {
            "topic": "Hooks & State",
            "difficulty": "intermediate",
            "question": "Why should you pass a functional updater setCount(c => c + 1) when updating state from previous state?",
            "options": [
                "It skips re-rendering",
                "It avoids stale closures when multiple updates are batched",
                "It persists state to localStorage",
                "It mutates state synchronously",
            ],
            "correct_index": 1,
            "explanation": "Functional updaters receive the latest queued state, preventing stale closure bugs in batched updates.",
        },
        {
            "topic": "Hooks & State",
            "difficulty": "intermediate",
            "question": "When does a useEffect cleanup function execute?",
            "options": [
                "Only when the app closes",
                "Before the effect re-runs on dependency change and on unmount",
                "Immediately after setState",
                "Only on strict mode errors",
            ],
            "correct_index": 1,
            "explanation": "React runs the previous effect's cleanup before re-running the effect and when the component unmounts.",
        },
        {
            "topic": "Rendering & Performance",
            "difficulty": "intermediate",
            "question": "Why is using array index as a React `key` problematic for dynamic lists that reorder or delete items?",
            "options": [
                "It causes a TypeScript compile error",
                "React matches components by index, mixing up local state and DOM nodes",
                "It disables CSS classes",
                "It triggers infinite loops",
            ],
            "correct_index": 1,
            "explanation": "Stable unique IDs let React reconcile moved/deleted items without reusing the wrong component state.",
        },
        {
            "topic": "Rendering & Performance",
            "difficulty": "intermediate",
            "question": "What does `useMemo` cache across renders?",
            "options": ["A DOM reference", "The computed return value of a function", "An HTTP response on disk", "A CSS stylesheet"],
            "correct_index": 1,
            "explanation": "useMemo memoizes an expensive computed value until its dependency array changes.",
        },
        {
            "topic": "TypeScript Types",
            "difficulty": "intermediate",
            "question": "What is the key safety advantage of `unknown` over `any` in TypeScript?",
            "options": [
                "`unknown` compiles faster",
                "`unknown` requires type narrowing before accessing properties or calling methods",
                "`unknown` disables null checks",
                "`unknown` is only for arrays",
            ],
            "correct_index": 1,
            "explanation": "Unlike `any`, `unknown` enforces runtime type checks/narrowing before operations are permitted.",
        },
        {
            "topic": "TypeScript Types",
            "difficulty": "intermediate",
            "question": "What does a discriminated union (e.g. `status: 'ok' | 'err'`) enable in TypeScript?",
            "options": [
                "Automatic SQL queries",
                "Exhaustive type narrowing in switch/if branches",
                "Runtime JSON validation without code",
                "Faster Vite bundling",
            ],
            "correct_index": 1,
            "explanation": "A shared literal tag lets TypeScript narrow each union member cleanly and check exhaustiveness.",
        },
        {
            "topic": "Async & Data Fetching",
            "difficulty": "intermediate",
            "question": "How do you prevent a stale fetch response from overwriting newer state in `useEffect`?",
            "options": [
                "Use `var` instead of `const`",
                "Use an `AbortController` or a `cancelled` boolean in the effect cleanup",
                "Remove the dependency array",
                "Call `JSON.stringify` twice",
            ],
            "correct_index": 1,
            "explanation": "Aborting or ignoring the older request in cleanup prevents race conditions on rapid input changes.",
        },
        {
            "topic": "Async & Data Fetching",
            "difficulty": "beginner",
            "question": "Which HTTP status code range should `fetch` check via `res.ok` because `fetch` does NOT reject on it?",
            "options": ["Network offline errors", "4xx and 5xx HTTP error responses", "CORS preflight blocks", "DNS failures"],
            "correct_index": 1,
            "explanation": "`fetch` only rejects on network failures; 4xx/5xx responses resolve normally with `res.ok === false`.",
        },
    ],
    "system-design": [
        {
            "topic": "Caching & CDNs",
            "difficulty": "intermediate",
            "question": "In a Cache-Aside (Lazy Loading) pattern, what happens on a cache miss?",
            "options": [
                "The request fails with 404",
                "The app reads from the DB, writes the result to cache, and returns it",
                "The cache automatically queries the DB",
                "The CDN restarts",
            ],
            "correct_index": 1,
            "explanation": "In Cache-Aside, the application handles misses by fetching from DB and populating the cache.",
        },
        {
            "topic": "Caching & CDNs",
            "difficulty": "advanced",
            "question": "What is a 'cache stampede' (thundering herd)?",
            "options": [
                "A disk full error on Redis",
                "Many concurrent requests miss an expired hot key simultaneously and overload the DB",
                "Too many CDN edge locations",
                "Browser localStorage overflow",
            ],
            "correct_index": 1,
            "explanation": "When a popular key expires, concurrent misses hit the DB at once unless mitigated by locking or jitter.",
        },
        {
            "topic": "Database Indexing & SQL",
            "difficulty": "intermediate",
            "question": "Why does a B-Tree index on `(last_name, first_name)` speed up `WHERE last_name = 'Patel'` but NOT `WHERE first_name = 'Asha'`?",
            "options": [
                "B-Trees only store numbers",
                "Composite indexes follow the leftmost prefix rule",
                "SQL ignores `first_name` columns",
                "Hash joins require 3 columns",
            ],
            "correct_index": 1,
            "explanation": "Composite B-Tree indexes are sorted by the leading column first, so queries skipping it cannot seek directly.",
        },
        {
            "topic": "Database Indexing & SQL",
            "difficulty": "intermediate",
            "question": "What is the main trade-off of adding many indexes to a write-heavy SQL table?",
            "options": [
                "SELECT queries become slower",
                "INSERT/UPDATE/DELETE operations slow down because each index must be updated",
                "Primary keys stop working",
                "Transactions lose ACID guarantees",
            ],
            "correct_index": 1,
            "explanation": "Every write must maintain all indexes on the table, increasing write latency and storage.",
        },
        {
            "topic": "Load Balancing & Scaling",
            "difficulty": "intermediate",
            "question": "Why should web servers behind a load balancer be stateless?",
            "options": [
                "So they don't need HTTPS",
                "So any server can handle any request and instances can scale horizontally",
                "To avoid using JSON",
                "To eliminate databases",
            ],
            "correct_index": 1,
            "explanation": "Stateless servers allow round-robin/least-connections routing and effortless auto-scaling.",
        },
        {
            "topic": "Load Balancing & Scaling",
            "difficulty": "intermediate",
            "question": "Which load-balancing algorithm adapts best when request durations vary widely?",
            "options": ["Random", "Least Connections", "Static IP Hash", "Round Robin"],
            "correct_index": 1,
            "explanation": "Least Connections routes new traffic to the instance with the fewest active in-flight requests.",
        },
        {
            "topic": "Consistency & Queues",
            "difficulty": "intermediate",
            "question": "Why do distributed systems use an asynchronous message queue (e.g. Kafka/RabbitMQ) for tasks like sending emails or video encoding?",
            "options": [
                "To make HTTP requests synchronous",
                "To decouple producers from consumers, absorb traffic spikes, and retry failures",
                "To replace primary keys",
                "To bypass TLS encryption",
            ],
            "correct_index": 1,
            "explanation": "Queues buffer spikes, keep user-facing latency low, and support reliable retries.",
        },
        {
            "topic": "Consistency & Queues",
            "difficulty": "advanced",
            "question": "Why should queue consumers be idempotent?",
            "options": [
                "To encrypt payloads",
                "Because at-least-once delivery can deliver the same message more than once",
                "To reduce message size",
                "To avoid using JSON",
            ],
            "correct_index": 1,
            "explanation": "At-least-once delivery guarantees no message loss, so duplicates must be safe to process.",
        },
    ],
}


def _match_preset(topic: str) -> Optional[dict]:
    low = (topic or "").strip().lower()
    for p in PRESETS:
        if low == p["id"] or low == p["title"].lower() or p["id"].replace("-", " ") in low:
            return p
    if any(k in low for k in ("python", "dsa", "algorithm", "data structure")):
        return PRESETS[0]
    if any(k in low for k in ("machine learning", "ml", "neural", "ai model")):
        return PRESETS[1]
    if any(k in low for k in ("react", "typescript", "frontend", "tsx")):
        return PRESETS[2]
    if any(k in low for k in ("system design", "database", "sql", "caching", "distributed")):
        return PRESETS[3]
    return None


def _doc_fallback_quiz(text: str, title: str, difficulty: str, num_questions: int, focus_topics: List[str]) -> GeneratedQuiz:
    """Build deterministic comprehension questions from uploaded notes/PDF when AI is unavailable."""
    lines = [ln.strip() for ln in text.splitlines() if len(ln.strip()) >= 25]
    sentences = []
    for ln in lines:
        for s in re.split(r"(?<=[.!?])\s+", ln):
            s = s.strip()
            if 35 <= len(s) <= 220:
                sentences.append(s)
    if not sentences:
        sentences = [text[:200].strip()]

    # Extract candidate technical/content terms across the document for distractors
    vocab = []
    for w in re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{4,22}\b", text):
        lw = w.lower()
        if lw not in {"about", "above", "after", "again", "against", "because", "before", "being", "below",
                      "between", "could", "during", "every", "first", "found", "great", "however", "never",
                      "other", "should", "since", "still", "their", "there", "these", "thing", "think",
                      "those", "three", "through", "under", "using", "where", "which", "while", "would"}:
            if w not in vocab:
                vocab.append(w)

    questions: List[QuizQuestion] = []
    section_names = focus_topics or ["Core Concepts", "Key Mechanisms", "Applied Details", "Review & Edge Cases"]
    for i, sent in enumerate(sentences):
        if len(questions) >= num_questions:
            break
        words = re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{4,22}\b", sent)
        target = next((w for w in reversed(words) if w in vocab), words[0] if words else "")
        if not target:
            continue
        blanked = re.sub(rf"\b{re.escape(target)}\b", "______", sent, count=1)
        distractors = [v for v in vocab if v.lower() != target.lower()][:3]
        while len(distractors) < 3:
            distractors.append(f"Concept {len(distractors) + 1}")
        opts = distractors + [target]
        cidx = (i + len(target)) % 4
        opts[cidx], opts[-1] = opts[-1], opts[cidx]
        topic = section_names[i % len(section_names)]
        questions.append(QuizQuestion(
            id=f"q{len(questions) + 1}",
            topic=topic,
            difficulty=difficulty,
            question=f"Based on your notes, fill in the missing term: \"{blanked}\"",
            options=opts,
            correct_index=cidx,
            explanation=f"From source notes: \"{sent}\"",
        ))

    if not questions:
        return _topic_fallback_quiz(title or "Study Notes", difficulty, num_questions, focus_topics)
    return GeneratedQuiz(title=f"Diagnostic: {title}", subject=title, questions=questions)


def _topic_fallback_quiz(topic: str, difficulty: str, num_questions: int, focus_topics: List[str]) -> GeneratedQuiz:
    preset = _match_preset(topic)
    if preset:
        bank = CURATED_BANKS[preset["id"]]
        if focus_topics:
            fl = {t.lower() for t in focus_topics}
            filtered = [q for q in bank if q["topic"].lower() in fl]
            if filtered:
                bank = filtered + [q for q in bank if q not in filtered]
        selected = bank[:max(4, min(num_questions, len(bank)))]
        qs = [QuizQuestion(id=f"q{i + 1}", **q) for i, q in enumerate(selected)]
        return GeneratedQuiz(title=f"Diagnostic: {preset['title']}", subject=preset["title"], questions=qs)

    subtopics = focus_topics or [
        f"{topic}: Core Concepts",
        f"{topic}: Practical Application",
        f"{topic}: Common Pitfalls",
        f"{topic}: Optimization & Tradeoffs",
    ]
    templates = [
        ("Which statement best describes the primary purpose of {st}?",
         ["It structures core workflows and reduces ambiguity", "It replaces all runtime validation", "It eliminates the need for testing", "It only applies to legacy systems"], 0),
        ("When applying {st} in practice, what should you verify first?",
         ["Boundary conditions and core assumptions", "Unrelated UI styling", "Skipping baseline measurements", "Hardcoding production secrets"], 0),
        ("What is the most common mistake learners make with {st}?",
         ["Confusing symptoms with root-cause constraints", "Writing clear unit tests", "Documenting invariants", "Measuring outcomes"], 0),
        ("How do you validate mastery of {st}?",
         ["Solve an unseen problem and explain why each step works", "Memorize definitions without practice", "Copy a template blindly", "Avoid edge cases"], 0),
    ]
    qs: List[QuizQuestion] = []
    for i in range(min(max(4, num_questions), 8)):
        st = subtopics[i % len(subtopics)]
        q_tmpl, opts, cidx = templates[i % len(templates)]
        qs.append(QuizQuestion(
            id=f"q{i + 1}",
            topic=st,
            difficulty=difficulty,
            question=q_tmpl.format(st=st),
            options=opts,
            correct_index=cidx,
            explanation=f"Rule-based diagnostic item for {st}. Configure GEMINI_API_KEY for domain-specific AI questions.",
        ))
    return GeneratedQuiz(title=f"Diagnostic: {topic}", subject=topic, questions=qs)


def _course_fallback_quiz(
    course: dict,
    difficulty: str,
    num_questions: int,
    focus_topics: List[str],
) -> GeneratedQuiz:
    """Build an offline quiz that still covers the selected free-course topics."""
    topics = [t.strip() for t in (focus_topics or course.get("topics") or []) if t.strip()]
    if not topics:
        topics = [course.get("title", "Course topic")]
    templates = [
        ("Which statement best describes the main goal of {st}?",
         ["It provides a core framework and vocabulary for solving related problems",
          "It replaces all need for practice and testing",
          "It only applies to legacy systems",
          "It is unrelated to the rest of the course"], 0),
        ("When studying {st}, what is the best first step?",
         ["Identify the key definitions, assumptions, and boundary conditions",
          "Memorize every advanced edge case immediately",
          "Skip worked examples and go straight to the exam",
          "Ignore feedback from practice questions"], 0),
        ("Which activity best builds practical mastery of {st}?",
         ["Solve an unseen problem and explain why each step works",
          "Read the topic title once without practice",
          "Copy a solution without understanding it",
          "Avoid testing until the final exam"], 0),
        ("What is a common mistake learners make with {st}?",
         ["Confusing surface symptoms with root-cause constraints",
          "Writing clear notes and examples",
          "Checking assumptions with small experiments",
          "Reviewing mistakes after practice"], 0),
        ("How should you verify that you truly understand {st}?",
         ["Explain it from scratch and apply it to a new example",
          "Recognize the term in a list",
          "Highlight the textbook page",
          "Watch a video without taking notes"], 0),
    ]
    target_count = max(8, min(10, int(num_questions or 8)))
    qs: List[QuizQuestion] = []
    for i in range(target_count):
        st = topics[i % len(topics)]
        q_tmpl, opts, cidx = templates[i % len(templates)]
        qs.append(QuizQuestion(
            id=f"q{i + 1}",
            topic=st,
            difficulty=difficulty,
            question=q_tmpl.format(st=st),
            options=list(opts),
            correct_index=cidx,
            explanation=f"Offline diagnostic item for '{st}'. Configure GEMINI_API_KEY to generate course-specific AI questions.",
        ))
    return GeneratedQuiz(title=f"Diagnostic: {course.get('title', 'Free Course')}", subject=course.get("title", "Free Course"), questions=qs)


def generate_quiz(
    subject: str,
    difficulty: str = "intermediate",
    num_questions: int = 8,
    document_text: Optional[str] = None,
    focus_topics: Optional[List[str]] = None,
    course: Optional[dict] = None,
) -> Tuple[GeneratedQuiz, str, str]:
    """Return (GeneratedQuiz, source, note)."""
    num_questions = max(4, min(10, int(num_questions or 8)))
    focus_topics = [t.strip() for t in (focus_topics or []) if t.strip()]
    focus_line = f"- Focus specifically on these weak/target sub-topics: {', '.join(focus_topics)}.\n" if focus_topics else ""
    doc_block = f"\nSTUDY MATERIAL:\n{document_text[:15000]}\n" if document_text else ""
    course_line = ""
    if course:
        course_topics = ", ".join(course.get("topics") or [])
        course_line = (
            f"Free course syllabus: {course.get('title')} by {course.get('source')}.\n"
            f"Course topics that must be covered: {course_topics}.\n"
            f"- Ensure every question maps to one of the course topics above so the diagnostic can recommend targeted study.\n"
        )

    prompt = (
        f"You are an expert Personal Learning Coach. Create a diagnostic multiple-choice quiz as ONE JSON object.\n"
        f"Subject: {subject}\n"
        f"{course_line}"
        f"Difficulty: {difficulty}\n"
        f"Number of questions: {num_questions}\n"
        f"Rules:\n"
        f"- Distribute questions evenly across 3 to 4 clear sub-topics so we can diagnose weak areas.\n"
        f"{focus_line}"
        f"- Each question must have exactly 4 concise, plausible options and 1 unambiguous correct_index (0-3).\n"
        f"- Include a brief, accurate explanation for why the correct answer is right.\n"
        f"- Do not include markdown fences or extra text outside JSON.\n"
        f"JSON shape:\n"
        f'{{"title": str, "subject": str, "questions": [{{"topic": str, "difficulty": "beginner|intermediate|advanced", "question": str, "options": [str, str, str, str], "correct_index": int, "explanation": str}}]}}'
        f"{doc_block}"
    )
    try:
        raw = call_gemini_json(prompt)
        quiz = GeneratedQuiz.model_validate(raw)
        if not quiz.questions:
            raise AIUnavailable("Gemini returned 0 questions.")
        for i, q in enumerate(quiz.questions[:num_questions], 1):
            q.id = f"q{i}"
        quiz.questions = quiz.questions[:num_questions]
        if not quiz.subject:
            quiz.subject = subject
        if not quiz.title:
            quiz.title = f"Diagnostic: {subject}"
        return quiz, "gemini", ""
    except (AIUnavailable, ValidationError) as e:
        note = f"AI unavailable ({str(e).rstrip('.')}). Showing curated/rule-based diagnostic, NOT AI results."
        if course:
            return _course_fallback_quiz(course, difficulty, num_questions, focus_topics), "fallback", note
        if document_text:
            return _doc_fallback_quiz(document_text, subject, difficulty, num_questions, focus_topics), "fallback", note
        return _topic_fallback_quiz(subject, difficulty, num_questions, focus_topics), "fallback", note


def classify_mastery(pct: int) -> Tuple[str, str]:
    """Map percentage score to 3 levels (Strong, Medium, Weak) and corresponding risk level."""
    if pct >= 80:
        return "Strong", "Low Risk"
    if pct >= 50:
        return "Medium", "Medium Risk"
    return "Weak", "High Risk"


def compute_overall_risk(topic_scores: List[dict], overall_score: int) -> Tuple[int, str]:
    """Compute overall risk score (0-100) and risk level from Weak/Medium/Strong topic levels."""
    if not topic_scores:
        return 0, "Low Risk"
    weak_count = sum(1 for t in topic_scores if t.get("status") == "Weak")
    medium_count = sum(1 for t in topic_scores if t.get("status") == "Medium")
    risk_score = round((weak_count * 100 + medium_count * 50) / len(topic_scores))
    if weak_count >= 2 or (weak_count >= 1 and overall_score < 60) or overall_score < 50:
        risk_level = "High Risk"
    elif weak_count >= 1 or medium_count >= 1 or overall_score < 80:
        risk_level = "Medium Risk"
    else:
        risk_level = "Low Risk"
    return risk_score, risk_level


def grade_quiz(questions: List[dict], answers: Dict[str, int]) -> dict:
    """Deterministically grade quiz answers and compute topic-wise scores, levels & risk."""
    by_topic: Dict[str, Dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    correct_total = 0
    item_results = []

    for q in questions:
        qid = q["id"]
        topic = q["topic"]
        selected = answers.get(qid, -1)
        is_correct = selected == q["correct_index"]
        by_topic[topic]["total"] += 1
        if is_correct:
            by_topic[topic]["correct"] += 1
            correct_total += 1
        item_results.append({
            "question_id": qid,
            "topic": topic,
            "question": q["question"],
            "options": q["options"],
            "selected_index": selected,
            "correct_index": q["correct_index"],
            "is_correct": is_correct,
            "explanation": q.get("explanation", ""),
        })

    total = len(questions) or 1
    overall_score = round(100 * correct_total / total)
    topic_scores = []
    for topic, counts in by_topic.items():
        pct = round(100 * counts["correct"] / counts["total"])
        status, topic_risk = classify_mastery(pct)
        topic_scores.append({
            "topic": topic,
            "correct": counts["correct"],
            "total": counts["total"],
            "percentage": pct,
            "status": status,
            "risk_level": topic_risk,
        })
    topic_scores.sort(key=lambda x: (x["percentage"], x["topic"]))

    risk_score, risk_level = compute_overall_risk(topic_scores, overall_score)
    weak_topics = [t["topic"] for t in topic_scores if t["status"] in ("Weak", "Medium")]
    strong_topics = [t["topic"] for t in topic_scores if t["status"] == "Strong"]

    if weak_topics:
        summary = (
            f"Scored {correct_total}/{len(questions)} ({overall_score}%) — {risk_level} ({risk_score}/100). "
            f"Topics needing focus: {', '.join(weak_topics)}."
        )
    else:
        summary = (
            f"Strong diagnostic result: {correct_total}/{len(questions)} ({overall_score}%) — {risk_level}. "
            f"All topics are Strong (>=80%); focus next on advanced edge cases."
        )
    if strong_topics and weak_topics:
        summary += f" Strongest area(s): {', '.join(strong_topics)}."

    return {
        "overall_score": overall_score,
        "correct_count": correct_total,
        "total_count": len(questions),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "topic_scores": topic_scores,
        "weak_topics": weak_topics,
        "diagnostic_summary": summary,
        "items": item_results,
    }


def _fallback_study_plan(
    subject: str,
    topic_scores: List[dict],
    weak_topics: List[str],
    missed_items: List[dict],
) -> GeneratedStudyPlan:
    targets = weak_topics or [t["topic"] for t in topic_scores[:2]] or [subject]
    pct_map = {t["topic"]: t["percentage"] for t in topic_scores}
    missed_by_topic: Dict[str, List[str]] = defaultdict(list)
    for m in missed_items:
        missed_by_topic[m["topic"]].append(m["question"])

    steps: List[StudyStep] = []
    for topic in targets[:4]:
        pct = pct_map.get(topic, 0)
        status, _ = classify_mastery(pct)
        prio = "Critical" if (status == "Weak" and pct < 25) else "High" if status == "Weak" else "Medium" if status == "Medium" else "Low"
        missed_hint = missed_by_topic[topic][0] if missed_by_topic.get(topic) else f"core concepts in {topic}"
        steps.append(StudyStep(
            order=len(steps) + 1,
            topic=topic,
            title=f"Rebuild foundations in {topic}",
            objective=f"Raise {topic} from {status} ({pct}%) to Strong (>=80%).",
            action=f"Review core mental models for {topic}, paying special attention to: {missed_hint[:110]}",
            practice_prompt=f"Write 3 concise examples or flashcards explaining {topic} from scratch without notes.",
            estimated_minutes=35 if status == "Weak" else 25,
            priority=prio,
            completed=False,
        ))

    if len(steps) < 3:
        primary = targets[0]
        steps.append(StudyStep(
            order=len(steps) + 1,
            topic=primary,
            title=f"Guided drills on {primary}",
            objective=f"Apply {primary} concepts under timed conditions.",
            action=f"Complete 5 targeted practice problems in {primary} and review every wrong step.",
            practice_prompt=f"Solve 2 medium-difficulty problems in {primary} and trace each edge case.",
            estimated_minutes=30,
            priority="High",
            completed=False,
        ))

    if len(steps) < 5:
        steps.append(StudyStep(
            order=len(steps) + 1,
            topic=", ".join(targets[:2]),
            title="Targeted re-quiz & mastery check",
            objective="Verify weak topics now score >=80%.",
            action="Use the 'Re-Quiz Weak Topics' button to test retention without looking at notes.",
            practice_prompt="Explain each missed diagnostic question aloud in 2 sentences before re-testing.",
            estimated_minutes=20,
            priority="Medium",
            completed=False,
        ))

    steps = steps[:5]
    for i, s in enumerate(steps, 1):
        s.order = i

    return GeneratedStudyPlan(
        title=f"Study Plan: {subject}",
        objective=f"Close gaps in {', '.join(targets[:3])} through {len(steps)} focused study steps.",
        completion_criteria="Complete all steps and score >=80% on a targeted weak-topics re-quiz.",
        steps=steps,
    )


def _attach_resources(plan: GeneratedStudyPlan, subject: str, course: Optional[dict] = None) -> GeneratedStudyPlan:
    """Attach a free catalog course/resource link to every study step."""
    for step in plan.steps:
        rec = recommend_course(subject, step.topic, preferred=course)
        if rec:
            step.resource_title = rec.get("title", "")
            step.resource_url = rec.get("source_url", "")
            step.resource_source = rec.get("source", "")
    return plan


def generate_study_plan(
    subject: str,
    overall_score: int,
    topic_scores: List[dict],
    weak_topics: List[str],
    missed_items: List[dict],
    course: Optional[dict] = None,
) -> Tuple[GeneratedStudyPlan, str, str]:
    """Generate a strictly 3-5 step focused study plan using Gemini or deterministic fallback."""
    missed_text = "\n".join(
        f"- [{m['topic']}] Q: {m['question']} (Correct: {m['options'][m['correct_index']]})"
        for m in missed_items[:8]
    ) or "- No missed questions; focus on stretch mastery."
    scores_text = ", ".join(f"{t['topic']}: {t['percentage']}% ({t['status']} / {t.get('risk_level', '')})" for t in topic_scores)
    course_line = ""
    if course:
        course_line = (
            f"Free course resource: {course.get('title')} by {course.get('source')} ({course.get('source_url')}).\n"
            f"- Where useful, explicitly send the learner to this free course to close each weak topic.\n"
        )

    prompt = (
        f"You are an AI Personal Learning Coach. Build a focused 3 to 5 step study plan as ONE JSON object.\n"
        f"Subject: {subject}\n"
        f"{course_line}"
        f"Overall diagnostic score: {overall_score}%\n"
        f"Topic-wise levels (Strong >=80%, Medium 50-79%, Weak <50%): {scores_text}\n"
        f"Topics needing focus (Weak/Medium): {', '.join(weak_topics) if weak_topics else 'None (all Strong)'}\n"
        f"Missed questions:\n{missed_text}\n\n"
        f"Rules:\n"
        f"- Produce STRICTLY between 3 and 5 concrete, ordered steps.\n"
        f"- Target Weak (High Risk) topics first with Critical/High priority, then Medium (Medium Risk) topics.\n"
        f"- End with a verification/re-quiz step.\n"
        f"- priority must be one of Critical, High, Medium, Low.\n"
        f"- estimated_minutes must be an integer between 15 and 90.\n"
        f"JSON shape:\n"
        f'{{"title": str, "objective": str, "completion_criteria": str, "steps": [{{"order": int, "topic": str, "title": str, "objective": str, "action": str, "practice_prompt": str, "estimated_minutes": int, "priority": "Critical|High|Medium|Low"}}]}}'
    )
    try:
        raw = call_gemini_json(prompt)
        plan = GeneratedStudyPlan.model_validate(raw)
        if len(plan.steps) < 3:
            raise AIUnavailable("Gemini returned fewer than 3 study steps.")
        plan.steps = plan.steps[:5]
        for i, s in enumerate(plan.steps, 1):
            s.order = i
            s.completed = False
        if not plan.title:
            plan.title = f"Study Plan: {subject}"
        if not plan.objective:
            plan.objective = f"Improve weak areas in {subject}."
        if not plan.completion_criteria:
            plan.completion_criteria = "Complete all steps and pass a targeted re-quiz (>=80%)."
        return _attach_resources(plan, subject, course), "gemini", ""
    except (AIUnavailable, ValidationError) as e:
        note = f"AI unavailable ({str(e).rstrip('.')}). Showing rule-based study plan, NOT AI results."
        plan = _fallback_study_plan(subject, topic_scores, weak_topics, missed_items)
        return _attach_resources(plan, subject, course), "fallback", note
