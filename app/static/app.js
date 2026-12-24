// Modal forms: <button data-open-dialog="ID"> opens <dialog id="ID" class="modal">.
// A dialog rendered with data-open-on-load (a rejected submission) opens right away.
// Closing a dialog in any way (button, Esc, backdrop) resets its form for the next opening.

function resetDialogForm(dialog) {
  const form = dialog.querySelector("form");
  if (!form) return;
  form.querySelectorAll("input, textarea").forEach((input) => {
    input.value = input.dataset.resetValue ?? "";
  });
  form.querySelectorAll("select").forEach((select) => {
    select.value = select.dataset.resetValue ?? "";
    select.dispatchEvent(new Event("change"));
  });
  form.querySelectorAll(".field-error, .alert").forEach((element) => element.remove());
  form.querySelectorAll(".has-error").forEach((field) => field.classList.remove("has-error"));
}

function focusFirstField(dialog) {
  const field = dialog.querySelector(".has-error input, .has-error select, input, select");
  if (field) field.focus();
}

document.querySelectorAll("dialog.modal").forEach((dialog) => {
  dialog.querySelectorAll("[data-close-dialog]").forEach((button) => {
    button.addEventListener("click", () => dialog.close());
  });
  // A click on the dimmed backdrop (outside the dialog box) closes it.
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => resetDialogForm(dialog));
  if (dialog.hasAttribute("data-open-on-load")) {
    dialog.showModal();
    focusFirstField(dialog);
  }
});

document.querySelectorAll("[data-open-dialog]").forEach((button) => {
  button.addEventListener("click", () => {
    const dialog = document.getElementById(button.dataset.openDialog);
    dialog.showModal();
    focusFirstField(dialog);
  });
});
