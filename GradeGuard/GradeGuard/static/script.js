// Code 9: live what-if updates and delete confirmation.
document.querySelectorAll("form[data-confirm]").forEach(form => {
  form.addEventListener("submit", e => {
    if (!confirm(form.dataset.confirm)) e.preventDefault();
  });
});

const whatif = document.getElementById("whatif");
if (whatif) {
  let latest = 0;
  whatif.addEventListener("change", async () => {
    const run = ++latest;
    const grades = {};
    whatif.querySelectorAll("select[data-id]").forEach(s => grades[s.dataset.id] = s.value);
    const error = document.getElementById("whatif-error");
    try {
      const reply = await fetch("/api/whatif", {
        method: "POST",
        headers: {"Content-Type": "application/json",
                  "X-Token": document.querySelector('meta[name="token"]').content},
        body: JSON.stringify({grades})
      });
      if (!reply.ok) throw new Error();
      const data = await reply.json();
      if (run !== latest) return;
      for (const key of ["sgpa", "cgpa"])
        document.getElementById(key).textContent = data[key] === null ? "n/a" : data[key].toFixed(2);
      error.hidden = true;
    } catch {
      error.hidden = false;
    }
  });
}
