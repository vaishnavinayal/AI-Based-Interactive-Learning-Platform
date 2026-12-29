/**
 * quiz.js — Quiz page interactivity
 * • Multi-step question navigation (Previous / Next)
 * • Animated option selection
 * • Progress bar update
 * • Loading overlay on submit
 */

document.addEventListener('DOMContentLoaded', () => {
  const slides     = document.querySelectorAll('.question-slide');
  const prevBtn    = document.getElementById('btn-prev');
  const nextBtn    = document.getElementById('btn-next');
  const submitBtn  = document.getElementById('btn-submit');
  const counter    = document.getElementById('q-counter');
  const progressBar = document.getElementById('quiz-progress');
  const form       = document.getElementById('quiz-form');
  const loadingOverlay = document.getElementById('loading-overlay');

  let current = 0;
  const total = slides.length;

  function showQuestion(idx) {
    slides.forEach((s, i) => {
      s.classList.toggle('active', i === idx);
    });

    // Update counter
    if (counter) counter.textContent = `Question ${idx + 1} of ${total}`;

    // Update progress bar
    if (progressBar) {
      const pct = Math.round(((idx + 1) / total) * 100);
      progressBar.style.width = `${pct}%`;
    }

    // Button visibility
    if (prevBtn)   prevBtn.style.display   = idx === 0 ? 'none' : 'inline-flex';
    if (nextBtn)   nextBtn.style.display   = idx === total - 1 ? 'none' : 'inline-flex';
    if (submitBtn) submitBtn.style.display = idx === total - 1 ? 'inline-flex' : 'none';
  }

  // Option selection — click anywhere on the label row
  document.querySelectorAll('.option-label').forEach(label => {
    label.addEventListener('click', () => {
      const radio = label.querySelector('input[type="radio"]');
      if (!radio) return;

      // Deselect siblings
      const name = radio.name;
      document.querySelectorAll(`input[name="${name}"]`).forEach(r => {
        r.closest('.option-label')?.classList.remove('selected');
      });

      // Select clicked
      radio.checked = true;
      label.classList.add('selected');
    });
  });

  // Navigation
  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (current > 0) { current--; showQuestion(current); }
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      if (current < total - 1) { current++; showQuestion(current); }
    });
  }

  // Submit — show loading overlay
  if (form && loadingOverlay) {
    form.addEventListener('submit', () => {
      loadingOverlay.style.display = 'flex';
    });
  }

  // Keyboard shortcuts: ArrowLeft/ArrowRight
  document.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' && current < total - 1) { current++; showQuestion(current); }
    if (e.key === 'ArrowLeft'  && current > 0)         { current--; showQuestion(current); }
  });

  // Init
  showQuestion(0);
});
