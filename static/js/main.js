document.addEventListener('DOMContentLoaded', function () {
  // Auto-dismiss alerts after 4 seconds
  setTimeout(function () {
    document.querySelectorAll('.alert.alert-dismissible').forEach(function (alert) {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    });
  }, 4000);

  // Auto-generate slug from name
  const nameInput = document.querySelector('input[name="name"]');
  const slugInput = document.querySelector('input[name="slug"]');
  if (nameInput && slugInput && slugInput.value === '') {
    nameInput.addEventListener('input', function () {
      slugInput.value = nameInput.value
        .toLowerCase().trim()
        .replace(/[^\w\s-]/g, '')
        .replace(/[\s_-]+/g, '-')
        .replace(/^-+|-+$/g, '');
    });
  }

  // Support widget toggle
  const toggleBtn = document.getElementById('supportToggle');
  const menu = document.getElementById('supportMenu');
  if (toggleBtn && menu) {
    toggleBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      menu.classList.toggle('open');
    });
    document.addEventListener('click', function () {
      menu.classList.remove('open');
    });
  }
});
