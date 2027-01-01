(() => {
  let active;

  function close() {
    if (active) active.hidden = true;
    active = null;
  }

  function show(icon, scroll) {
    const description = icon.querySelector('[role="tooltip"]');
    if (active !== description) close();
    active = description;
    active.hidden = false;
    if (scroll) active.scrollIntoView({ block: 'nearest' });
  }

  // The weekly reading can replace the icons after the calendar request finishes.
  document.addEventListener('pointerover', event => {
    if (event.pointerType !== 'mouse') return;
    const icon = event.target.closest('.portion-icon');
    if (icon && !icon.contains(event.relatedTarget)) show(icon, false);
  });
  document.addEventListener('pointerout', event => {
    if (event.pointerType !== 'mouse' || !active) return;
    const icon = active.parentElement;
    if (icon.contains(event.target) && !icon.contains(event.relatedTarget) &&
        !icon.querySelector('button:focus-visible')) close();
  });
  document.addEventListener('focusin', event => {
    const button = event.target.closest('.portion-icon button:focus-visible');
    if (button) show(button.parentElement, true);
  });
  document.addEventListener('focusout', event => {
    if (active && active.parentElement.contains(event.target)) close();
  });
  document.addEventListener('click', event => {
    const button = event.target.closest('.portion-icon button');
    if (!button) return;
    const icon = button.parentElement;
    if ((event.pointerType === 'touch' || event.pointerType === 'pen') && active?.parentElement === icon) {
      close();
    } else {
      show(icon, true);
    }
  });
  document.addEventListener('pointerdown', event => {
    if (active && !active.parentElement.contains(event.target)) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') close();
  });
})();
