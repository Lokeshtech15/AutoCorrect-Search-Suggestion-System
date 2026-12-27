export default function HowItWorks() {
  const steps = [
    {
      number: "1",
      title: "User enters a product search query",
      description:
        "As you type in the ShopSmart search bar, queries are debounced by 200 ms before calling the FastAPI backend.",
    },
    {
      number: "2",
      title: "Prefix matching for incomplete words",
      description:
        "Partial words like 'ama' match dictionary and product terms with Python startswith() ranked by word frequency.",
    },
    {
      number: "3",
      title: "Levenshtein DP detects spelling mistakes",
      description:
        "Misspellings like 'iphnoe', 'headphnes', and 'samsng' are scored with dynamic programming edit distance (T = 2).",
    },
    {
      number: "4",
      title: "Length filtering removes impossible candidates",
      description:
        "Candidates where |len(query) - len(word)| > T are skipped immediately without running the DP recurrence.",
    },
    {
      number: "5",
      title: "Rolling rows optimize memory consumption",
      description:
        "The optimized DP engine keeps only two 1D rows instead of allocating a complete 2D matrix per comparison.",
    },
    {
      number: "6",
      title: "Ranked by distance and frequency",
      description:
        "Top five suggestions are ordered by lowest edit distance first, then highest word frequency descending.",
    },
  ];

  return (
    <section id="how-it-works" className="info-section">
      <div className="container">
        <div className="section-heading">
          <h2>How AutoCorrect Search Works</h2>
          <p>
            Every suggestion in the ShopSmart search bar comes directly from our
            Python FastAPI backend and Levenshtein Edit Distance algorithms.
          </p>
        </div>

        <div className="steps-grid">
          {steps.map((step) => (
            <article key={step.number} className="info-card">
              <div className="step-number">{step.number}</div>
              <h3>{step.title}</h3>
              <p>{step.description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
