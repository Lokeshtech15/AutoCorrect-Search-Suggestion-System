export default function HowItWorks() {
  const steps = [
    {
      number: "1",
      title: "Prefix Matching",
      description:
        "For incomplete words such as 'ama', the backend matches dictionary words with Python startswith() and ranks them by word frequency.",
    },
    {
      number: "2",
      title: "Levenshtein Edit Distance",
      description:
        "When a word contains a typo like 'amazom', dynamic programming counts the minimum insertions, deletions, and substitutions to match dictionary words within threshold T = 2.",
    },
    {
      number: "3",
      title: "Length Filter & Rolling Rows",
      description:
        "The optimized engine skips candidates where |len(query) - len(word)| > T and replaces the full 2D matrix with two rolling 1D rows to save memory.",
    },
  ];

  return (
    <section id="how-it-works" className="section">
      <div className="container">
        <div className="section-heading">
          <h2>How the correction engine works</h2>
          <p>
            Suggestions stay non-intrusive beneath the search box — your input
            only changes when you choose a word.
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
