const uploadZone  = document.getElementById('uploadZone');
const browseBtn   = document.getElementById('browseBtn');
const cvFile      = document.getElementById('cvFile');
const uploadStatus = document.getElementById('uploadStatus');
const statusFill  = document.getElementById('statusFill');
const statusMsg   = document.getElementById('statusMsg');
const uploadResult = document.getElementById('uploadResult');

/* ─── Browse / Drag ──────────────────────────────────────────── */
if (browseBtn && uploadZone && cvFile) {
  browseBtn.addEventListener('click', () => cvFile.click());
  uploadZone.addEventListener('click', (e) => { if (e.target !== browseBtn) cvFile.click(); });

  cvFile.addEventListener('change', () => {
    if (cvFile.files[0]) handleUpload(cvFile.files[0]);
  });

  uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
  uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
  uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleUpload(file);
  });
}

/* ─── Upload handler ─────────────────────────────────────────── */
async function handleUpload(file) {
  const lower = file.name.toLowerCase();
  if (!lower.endsWith('.docx') && !lower.endsWith('.pdf')) {
    showResult(uploadResult, 'Please upload a .docx or .pdf file.', 'error');
    return;
  }

  uploadResult.hidden = true;
  uploadStatus.hidden = false;
  statusFill.style.width = '0%';
  statusMsg.textContent = 'Uploading…';

  animateFill(30, 800);

  const formData = new FormData();
  formData.append('cv_file', file);

  try {
    statusMsg.textContent = 'Parsing CV with Cursor…';
    animateFill(70, 3000);

    const res = await fetch('/admin/upload', { method: 'POST', body: formData });
    const data = await res.json();

    animateFill(100, 300);
    await sleep(400);
    uploadStatus.hidden = true;

    if (data.success) {
      showResult(uploadResult, '✓ CV parsed and site updated successfully. <a href="/" target="_blank">View site ↗</a>', 'success');
      setTimeout(() => location.reload(), 1500);
    } else {
      showResult(uploadResult, '✕ ' + (data.error || 'Upload failed.'), 'error');
    }
  } catch (err) {
    uploadStatus.hidden = true;
    showResult(uploadResult, '✕ Network error: ' + err.message, 'error');
  }
}

function animateFill(target, duration) {
  const start = parseFloat(statusFill.style.width) || 0;
  const diff  = target - start;
  const startTime = performance.now();
  function step(now) {
    const t = Math.min((now - startTime) / duration, 1);
    statusFill.style.width = (start + diff * easeOut(t)) + '%';
    if (t < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
function sleep(ms)  { return new Promise(r => setTimeout(r, ms)); }

function showResult(el, html, type) {
  if (!el) return;
  el.hidden = false;
  el.className = 'admin-alert admin-alert--' + type;
  el.innerHTML = html;
}

/* ─── Sidebar nav active state ───────────────────────────────── */
document.querySelectorAll('.admin-nav-link').forEach(link => {
  link.addEventListener('click', function() {
    document.querySelectorAll('.admin-nav-link').forEach(l => l.classList.remove('active'));
    if (this.getAttribute('href').startsWith('#')) this.classList.add('active');
  });
});

/* ─── Contact email ──────────────────────────────────────────── */
const emailForm = document.getElementById('emailForm');
const emailResult = document.getElementById('emailResult');
const cvEmail = document.getElementById('cvEmail');
const emailSubmitBtn = document.getElementById('emailSubmitBtn');

if (emailForm) {
  emailForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = (cvEmail.value || '').trim();
    if (!email || !email.includes('@')) {
      showResult(emailResult, '✕ A valid email is required.', 'error');
      return;
    }
    emailSubmitBtn.disabled = true;
    try {
      const res = await fetch('/admin/cv-email', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Save failed.');
      showResult(emailResult, '✓ Email updated.', 'success');
      const previewSub = document.querySelector('.cv-preview__sub');
      if (previewSub) {
        const loc = previewSub.textContent.split('·')[0].trim();
        previewSub.textContent = loc ? `${loc} · ${email}` : email;
      }
    } catch (err) {
      showResult(emailResult, '✕ ' + err.message, 'error');
    } finally {
      emailSubmitBtn.disabled = false;
    }
  });
}

/* ─── Services CRUD ──────────────────────────────────────────── */
const serviceForm = document.getElementById('serviceForm');
const servicesResult = document.getElementById('servicesResult');
const servicesList = document.getElementById('servicesList');
const serviceIdInput = document.getElementById('serviceId');
const titlePt = document.getElementById('titlePt');
const titleEn = document.getElementById('titleEn');
const descPt = document.getElementById('descPt');
const descEn = document.getElementById('descEn');
const serviceSubmitBtn = document.getElementById('serviceSubmitBtn');
const serviceCancelBtn = document.getElementById('serviceCancelBtn');
const serviceFormHeading = document.getElementById('serviceFormHeading');

/* ─── Services drag & drop reorder ───────────────────────────── */
let dragItem = null;
let reorderSaving = false;

async function saveServicesOrder() {
  if (!servicesList || reorderSaving) return;
  const ids = [...servicesList.querySelectorAll('.service-admin-item')].map(el => el.dataset.id).filter(Boolean);
  if (ids.length < 2) return;
  reorderSaving = true;
  try {
    const res = await fetch('/admin/services/reorder', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order: ids }),
    });
    const data = await res.json();
    if (!data.success) throw new Error(data.error || 'Reorder failed.');
    showResult(servicesResult, '✓ Order saved.', 'success');
  } catch (err) {
    showResult(servicesResult, '✕ ' + err.message, 'error');
  } finally {
    reorderSaving = false;
  }
}

if (servicesList) {
  servicesList.querySelectorAll('.service-admin-item').forEach(item => {
    item.addEventListener('dragstart', (e) => {
      // Don't start drag from Edit/Delete buttons
      if (e.target.closest('.service-admin-item__actions') || e.target.closest('button.js-edit-service') || e.target.closest('button.js-delete-service')) {
        e.preventDefault();
        return;
      }
      dragItem = item;
      item.classList.add('is-dragging');
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', item.dataset.id || '');
    });

    item.addEventListener('dragend', () => {
      item.classList.remove('is-dragging');
      servicesList.querySelectorAll('.service-admin-item').forEach(el => el.classList.remove('is-drag-over'));
      dragItem = null;
      saveServicesOrder();
    });

    item.addEventListener('dragover', (e) => {
      e.preventDefault();
      e.dataTransfer.dropEffect = 'move';
      if (!dragItem || dragItem === item) return;
      const rect = item.getBoundingClientRect();
      const before = e.clientY < rect.top + rect.height / 2;
      item.classList.add('is-drag-over');
      if (before) {
        servicesList.insertBefore(dragItem, item);
      } else {
        servicesList.insertBefore(dragItem, item.nextSibling);
      }
    });

    item.addEventListener('dragleave', () => {
      item.classList.remove('is-drag-over');
    });

    item.addEventListener('drop', (e) => {
      e.preventDefault();
      item.classList.remove('is-drag-over');
    });
  });
}

function resetServiceForm() {
  serviceIdInput.value = '';
  serviceForm.reset();
  serviceFormHeading.textContent = 'Add service';
  serviceSubmitBtn.textContent = 'Add service';
  serviceCancelBtn.hidden = true;
}

function fillServiceForm(svc) {
  serviceIdInput.value = svc.id || '';
  titlePt.value = (svc.title && svc.title.pt) || '';
  titleEn.value = (svc.title && svc.title.en) || '';
  descPt.value = (svc.description && svc.description.pt) || '';
  descEn.value = (svc.description && svc.description.en) || '';
  serviceFormHeading.textContent = 'Edit service';
  serviceSubmitBtn.textContent = 'Save changes';
  serviceCancelBtn.hidden = false;
  serviceForm.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

if (serviceCancelBtn) {
  serviceCancelBtn.addEventListener('click', resetServiceForm);
}

document.querySelectorAll('.js-edit-service').forEach(btn => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.service-admin-item');
    const raw = item.querySelector('.service-admin-item__data');
    if (!raw) return;
    try {
      fillServiceForm(JSON.parse(raw.textContent));
    } catch (err) {
      showResult(servicesResult, '✕ Could not load service data.', 'error');
    }
  });
});

document.querySelectorAll('.js-delete-service').forEach(btn => {
  btn.addEventListener('click', async () => {
    const item = btn.closest('.service-admin-item');
    const id = item && item.dataset.id;
    if (!id) return;
    if (!confirm('Delete this service?')) return;
    try {
      const res = await fetch('/admin/services/' + encodeURIComponent(id), { method: 'DELETE' });
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Delete failed.');
      showResult(servicesResult, '✓ Service deleted.', 'success');
      setTimeout(() => location.reload(), 600);
    } catch (err) {
      showResult(servicesResult, '✕ ' + err.message, 'error');
    }
  });
});

if (serviceForm) {
  serviceForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      title: { pt: titlePt.value.trim(), en: titleEn.value.trim() },
      description: { pt: descPt.value.trim(), en: descEn.value.trim() },
    };
    if (!payload.title.pt && !payload.title.en) {
      showResult(servicesResult, '✕ Title is required (PT or EN).', 'error');
      return;
    }
    if (!payload.description.pt && !payload.description.en) {
      showResult(servicesResult, '✕ Description is required (PT or EN).', 'error');
      return;
    }
    const id = serviceIdInput.value.trim();
    serviceSubmitBtn.disabled = true;
    try {
      const res = await fetch(id ? '/admin/services/' + encodeURIComponent(id) : '/admin/services', {
        method: id ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Save failed.');
      showResult(servicesResult, id ? '✓ Service updated.' : '✓ Service added.', 'success');
      setTimeout(() => location.reload(), 700);
    } catch (err) {
      showResult(servicesResult, '✕ ' + err.message, 'error');
    } finally {
      serviceSubmitBtn.disabled = false;
    }
  });
}
