
const API_URL = "/api/memories";
const AI_WRITE_URL = "/api/ai/write-memory";

const gallery = document.getElementById("gallery");
const searchInput = document.getElementById("searchInput");
const categoryFilter = document.getElementById("categoryFilter");
const memoryForm = document.getElementById("memoryForm");
const successMessage = document.getElementById("successMessage");
const submitBtn = document.getElementById("submitBtn");
const cancelEditBtn = document.getElementById("cancelEditBtn");
const aiWriteBtn = document.getElementById("aiWriteBtn");
const aiStatus = document.getElementById("aiStatus");

const authSection = document.getElementById("authSection");
const appContent = document.getElementById("appContent");

let editingId = null;

const validCategories = [
  "self-love",
  "friendship",
  "achievement",
  "family",
  "random happiness"
];

// =========================
// LOGIN, REGISTER, LOGOUT
// =========================

async function enterApp() {
  authSection.style.display = "none";
  appContent.style.display = "block";
  await loadMemories();
}

document.getElementById("loginForm").addEventListener("submit", async function (e) {
  e.preventDefault();

  const message = document.getElementById("loginMessage");
  message.textContent = "";

  try {
    const response = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("loginUsername").value.trim(),
        password: document.getElementById("loginPassword").value
      })
    });

    const result = await response.json();

    if (!response.ok) {
      message.textContent = result.error || "Login gagal.";
      return;
    }

    document.getElementById("loginForm").reset();
    await enterApp();

  } catch (error) {
    message.textContent = "Tidak bisa terhubung ke server.";
  }
});

document.getElementById("registerForm").addEventListener("submit", async function (e) {
  e.preventDefault();

  const message = document.getElementById("registerMessage");
  message.textContent = "";

  try {
    const response = await fetch("/api/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("registerUsername").value.trim(),
        password: document.getElementById("registerPassword").value
      })
    });

    const result = await response.json();

    if (!response.ok) {
      message.textContent = result.error || "Registrasi gagal.";
      return;
    }

    document.getElementById("registerForm").reset();
    await enterApp();

  } catch (error) {
    message.textContent = "Tidak bisa terhubung ke server.";
  }
});

document.getElementById("logoutBtn").addEventListener("click", async function () {
  try {
    await fetch("/api/logout", { method: "POST" });
  } finally {
    stopEdit();
    appContent.style.display = "none";
    authSection.style.display = "block";
    document.getElementById("loginMessage").textContent = "";
    document.getElementById("registerMessage").textContent = "";
  }
});

async function checkLogin() {
  try {
    const response = await fetch("/api/me");

    if (response.ok) {
      await enterApp();
    } else {
      authSection.style.display = "block";
      appContent.style.display = "none";
    }
  } catch (error) {
    authSection.style.display = "block";
    appContent.style.display = "none";
  }
}

// =========================
// PESAN DAN VALIDASI
// =========================

function showMessage(text) {
  gallery.innerHTML = "";
  const p = document.createElement("p");
  p.className = "empty";
  p.textContent = text;
  gallery.appendChild(p);
}

function clearErrors() {
  document.querySelectorAll(".error").forEach(function (el) {
    el.textContent = "";
  });
  successMessage.textContent = "";
}

// =========================
// FITUR AI 1: AI MEMORY WRITER
// =========================

aiWriteBtn.addEventListener("click", async function () {
  clearErrors();
  aiStatus.textContent = "";

  const storyInput = document.getElementById("story");
  const titleInput = document.getElementById("title");
  const categorySelect = document.getElementById("category");

  const rawNotes = storyInput.value.trim() || titleInput.value.trim();
  const category = categorySelect.value || "random happiness";

  if (!rawNotes) {
    document.getElementById("error-story").textContent =
      "Tulis catatan singkat dulu di kolom cerita atau judul untuk dibantu AI.";
    storyInput.focus();
    return;
  }

  aiWriteBtn.disabled = true;
  aiWriteBtn.textContent = "⏳ Merangkai...";
  aiStatus.textContent = "AI sedang merangkai draf kenanganmu...";

  try {
    const response = await fetch(AI_WRITE_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notes: rawNotes, category: category })
    });

    const result = await response.json();

    if (!response.ok) {
      aiStatus.textContent = "";
      document.getElementById("error-story").textContent =
        result.error || "Gagal menghasilkan draf dengan AI.";
      return;
    }

    if (result.title) titleInput.value = result.title;
    if (result.story) storyInput.value = result.story;
    if (!categorySelect.value) categorySelect.value = category;

    if (result.caption) {
      aiStatus.textContent = `✨ Draf selesai! Saran caption: "${result.caption}"`;
    } else {
      aiStatus.textContent =
        "✨ Draf selesai! Silakan edit jika perlu lalu klik Simpan Kenangan.";
    }

  } catch (error) {
    aiStatus.textContent = "";
    document.getElementById("error-story").textContent =
      "Tidak bisa terhubung ke layanan AI. Pastikan backend berjalan.";
  } finally {
    aiWriteBtn.disabled = false;
    aiWriteBtn.textContent = "✨ Bantu Tulis AI";
  }
});

// =========================
// MENAMPILKAN KENANGAN
// =========================

function renderCard(memory) {
  const card = document.createElement("div");
  card.className = "card";

  const category = document.createElement("span");
  category.className = "category";
  category.textContent = memory.category;

  const title = document.createElement("h2");
  title.textContent = memory.title;

  const date = document.createElement("p");
  date.className = "date";
  date.textContent = memory.memory_date;

  const happiness = document.createElement("p");
  happiness.className = "happiness";
  happiness.textContent = "😊".repeat(memory.happiness_level);

  const actions = document.createElement("div");
  actions.className = "card-actions";

  const editBtn = document.createElement("button");
  editBtn.className = "btn-edit";
  editBtn.textContent = "Edit";
  editBtn.addEventListener("click", function () {
    askPin(function () {
      startEdit(memory);
    });
  });

  const deleteBtn = document.createElement("button");
  deleteBtn.className = "btn-delete";
  deleteBtn.textContent = "Hapus";
  deleteBtn.addEventListener("click", function () {
    askPin(function () {
      deleteMemory(memory);
    });
  });

  const readBtn = document.createElement("button");
  readBtn.className = "btn-read";
  readBtn.textContent = "Baca";
  readBtn.addEventListener("click", function () {
    openStory(memory);
  });

  actions.append(readBtn, editBtn, deleteBtn);
  card.append(category, title, date, happiness, actions);
  gallery.appendChild(card);
}

async function loadMemories() {
  const params = new URLSearchParams();
  const keyword = searchInput.value.trim();
  const category = categoryFilter.value;

  if (keyword !== "") params.set("search", keyword);
  if (category !== "") params.set("category", category);

  const query = params.toString();
  const url = query ? API_URL + "?" + query : API_URL;

  showMessage("Memuat kenangan...");

  try {
    const response = await fetch(url);

    if (response.status === 401) {
      authSection.style.display = "block";
      appContent.style.display = "none";
      return;
    }

    if (!response.ok) {
      showMessage("Gagal memuat kenangan (kode " + response.status + ").");
      return;
    }

    const memories = await response.json();

    if (memories.length === 0) {
      showMessage("Belum ada kenangan yang cocok.");
      return;
    }

    gallery.innerHTML = "";
    memories.forEach(renderCard);

  } catch (error) {
    showMessage("Tidak bisa terhubung ke server. Pastikan backend sudah jalan.");
  }
}

searchInput.addEventListener("input", loadMemories);
categoryFilter.addEventListener("change", loadMemories);

// =========================
// FITUR AI 2: SIMILAR MEMORIES
// =========================

const storyModal = document.getElementById("storyModal");
const similarList = document.getElementById("similarList");

async function loadSimilarMemories(memoryId) {
  similarList.innerHTML =
    '<p class="similar-empty">Mencari kenangan serupa...</p>';

  try {
    const response = await fetch(`${API_URL}/${memoryId}/similar`);

    if (response.status === 404) {
      similarList.innerHTML =
        '<p class="similar-empty">Belum ada data kemiripan untuk kenangan ini.</p>';
      return;
    }

    if (!response.ok) {
      similarList.innerHTML =
        '<p class="similar-empty">Kenangan serupa belum tersedia saat ini.</p>';
      return;
    }

    const items = await response.json();

    if (!Array.isArray(items) || items.length === 0) {
      similarList.innerHTML =
        '<p class="similar-empty">Belum ada kenangan serupa lainnya.</p>';
      return;
    }

    similarList.innerHTML = "";

    items.forEach(function (item) {
      const div = document.createElement("div");
      div.className = "similar-item";

      const header = document.createElement("div");
      header.className = "similar-item-header";

      const titleSpan = document.createElement("span");
      titleSpan.className = "similar-item-title";
      titleSpan.textContent = item.title;

      const scoreSpan = document.createElement("span");
      scoreSpan.className = "similar-score";

      const pct = Math.max(
        0,
        Math.min(100, Math.round((item.similarity_score || 0) * 100))
      );

      scoreSpan.textContent = `${pct}% mirip`;

      const snippet = document.createElement("p");
      snippet.className = "similar-item-snippet";
      snippet.textContent = item.story;

      header.append(titleSpan, scoreSpan);
      div.append(header, snippet);

      div.addEventListener("click", function () {
        openStory(item);
      });

      similarList.appendChild(div);
    });

  } catch (error) {
    similarList.innerHTML =
      '<p class="similar-empty">Gagal memuat kenangan serupa.</p>';
  }
}

function openStory(memory) {
  document.getElementById("modalCategory").textContent = memory.category;
  document.getElementById("modalTitle").textContent = memory.title;
  document.getElementById("modalDate").textContent = memory.memory_date;
  document.getElementById("modalStory").textContent = memory.story;
  document.getElementById("modalHappiness").textContent =
    "😊".repeat(memory.happiness_level);

  storyModal.style.display = "flex";
  loadSimilarMemories(memory.id);
}

function closeStory() {
  storyModal.style.display = "none";
}

document.getElementById("closeModal").addEventListener("click", closeStory);

storyModal.addEventListener("click", function (event) {
  if (event.target === storyModal) closeStory();
});

// =========================
// ADMIN PIN
// =========================

const pinModal = document.getElementById("pinModal");
const pinInput = document.getElementById("pinInput");
const pinMessage = document.getElementById("pinMessage");

let pendingAction = null;
let adminPin = "";

function askPin(action) {
  pendingAction = action;
  pinInput.value = "";
  pinMessage.textContent = "";
  pinMessage.className = "error";
  pinModal.style.display = "flex";
  pinInput.focus();
}

function closePin() {
  pinModal.style.display = "none";
  pendingAction = null;
}

async function submitPin() {
  const pin = pinInput.value.trim();
  pinMessage.className = "error";

  if (pin === "") {
    pinMessage.textContent = "PIN wajib diisi";
    return;
  }

  try {
    const response = await fetch("/api/verify-pin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin: pin })
    });

    if (response.status === 401 || response.status === 403) {
      pinMessage.textContent = "PIN salah, coba lagi";
      pinInput.value = "";
      return;
    }

    if (!response.ok) {
      pinMessage.textContent =
        "Gagal memeriksa PIN (kode " + response.status + ")";
      return;
    }

    adminPin = pin;
    pinMessage.className = "success";
    pinMessage.textContent = "PIN benar";

    const action = pendingAction;

    setTimeout(function () {
      closePin();
      if (action) action();
    }, 600);

  } catch (error) {
    pinMessage.textContent = "Tidak bisa terhubung ke server.";
  }
}

document.getElementById("pinSubmit").addEventListener("click", submitPin);
document.getElementById("closePin").addEventListener("click", closePin);

pinInput.addEventListener("keydown", function (event) {
  if (event.key === "Enter") submitPin();
});

pinModal.addEventListener("click", function (event) {
  if (event.target === pinModal) closePin();
});

// =========================
// EDIT KENANGAN
// =========================

function startEdit(memory) {
  editingId = memory.id;
  clearErrors();

  document.getElementById("title").value = memory.title;
  document.getElementById("story").value = memory.story;
  document.getElementById("memory_date").value = memory.memory_date;
  document.getElementById("category").value = memory.category;
  document.getElementById("happiness_level").value =
    memory.happiness_level;

  submitBtn.textContent = "Simpan Perubahan";
  cancelEditBtn.style.display = "block";
  memoryForm.scrollIntoView({ behavior: "smooth" });
}

function stopEdit() {
  editingId = null;
  adminPin = "";
  pendingAction = null;
  aiStatus.textContent = "";
  memoryForm.reset();
  submitBtn.textContent = "Simpan Kenangan";
  cancelEditBtn.style.display = "none";
}

cancelEditBtn.addEventListener("click", function () {
  stopEdit();
  clearErrors();
});

// =========================
// HAPUS KENANGAN
// =========================

async function deleteMemory(memory) {
  const sure = confirm(
    'Yakin mau menghapus kenangan "' + memory.title + '"?'
  );

  if (!sure) return;

  try {
    const response = await fetch(API_URL + "/" + memory.id, {
      method: "DELETE",
      headers: { "X-Admin-PIN": adminPin }
    });

    adminPin = "";

    if (response.status === 401 || response.status === 403) {
      alert("PIN salah atau kedaluwarsa. Klik Hapus lagi.");
      return;
    }

    if (!response.ok) {
      alert("Gagal menghapus kenangan (kode " + response.status + ").");
      return;
    }

    alert("Kenangan berhasil dihapus!");
    await loadMemories();

  } catch (error) {
    alert("Tidak bisa terhubung ke server. Pastikan backend sudah jalan.");
  }
}

// =========================
// SIMPAN KENANGAN BARU / EDIT
// =========================

memoryForm.addEventListener("submit", async function (event) {
  event.preventDefault();
  clearErrors();

  const title = document.getElementById("title").value.trim();
  const story = document.getElementById("story").value.trim();
  const memoryDate = document.getElementById("memory_date").value;
  const category = document.getElementById("category").value;
  const happiness = Number(
    document.getElementById("happiness_level").value
  );

  let valid = true;

  if (title === "") {
    document.getElementById("error-title").textContent =
      "Judul wajib diisi";
    valid = false;
  }

  if (story === "") {
    document.getElementById("error-story").textContent =
      "Cerita wajib diisi";
    valid = false;
  }

  if (memoryDate === "") {
    document.getElementById("error-memory_date").textContent =
      "Tanggal wajib diisi";
    valid = false;
  }

  if (!validCategories.includes(category)) {
    document.getElementById("error-category").textContent =
      "Pilih salah satu kategori";
    valid = false;
  }

  if (
    !Number.isInteger(happiness) ||
    happiness < 1 ||
    happiness > 5
  ) {
    document.getElementById("error-happiness_level").textContent =
      "Harus angka 1 sampai 5";
    valid = false;
  }

  if (!valid) return;

  try {
    const isEditing = editingId !== null;
    const url = isEditing
      ? API_URL + "/" + editingId
      : API_URL;

    const response = await fetch(url, {
      method: isEditing ? "PUT" : "POST",
      headers: isEditing
        ? {
            "Content-Type": "application/json",
            "X-Admin-PIN": adminPin
          }
        : {
            "Content-Type": "application/json"
          },
      body: JSON.stringify({
        title: title,
        story: story,
        memory_date: memoryDate,
        category: category,
        happiness_level: happiness
      })
    });

    const result = await response.json();

    if (response.status === 401 || response.status === 403) {
      stopEdit();
      document.getElementById("error-title").textContent =
        "PIN salah atau kedaluwarsa. Klik Edit lagi.";
      return;
    }

    if (response.status === 400 && result.details) {
      Object.keys(result.details).forEach(function (field) {
        const el = document.getElementById("error-" + field);
        if (el) el.textContent = result.details[field];
      });
      return;
    }

    if (!response.ok) {
      successMessage.textContent = "";
      document.getElementById("error-title").textContent =
        result.error || "Terjadi kesalahan di server.";
      return;
    }

    const wasEditing = editingId !== null;

    stopEdit();

    successMessage.textContent = wasEditing
      ? "Perubahan berhasil disimpan!"
      : "Kenangan berhasil disimpan!";

    await loadMemories();

  } catch (error) {
    document.getElementById("error-title").textContent =
      "Tidak bisa terhubung ke server. Pastikan backend sudah jalan.";
  }
});

// =========================
// CEK STATUS LOGIN SAAT HALAMAN DIBUKA
// =========================

checkLogin();
