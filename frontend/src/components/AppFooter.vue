<template>
  <footer class="app-footer">
    <span class="footer-brand">CodeLume</span>
    <span class="footer-copy">&copy; 2026 Rishab &amp; Swayam</span>
  </footer>
</template>

<style scoped>
.app-footer {
  padding: 1.5rem 2rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
  color: var(--text-muted);
  background: var(--bg-soft);
  margin-top: auto;
  z-index: 10;
}

.footer-brand {
  font-weight: 700;
  color: var(--primary);
}
</style>
