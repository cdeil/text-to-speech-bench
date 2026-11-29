for (const block of document.querySelectorAll("pre")) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "quiet copy";
  btn.textContent = "Copy prompt";
  btn.onclick = async () => {
    try {
      await navigator.clipboard.writeText(block.textContent.trim());
      btn.textContent = "Copied";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(block);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      btn.textContent = "Selected — copy with your keyboard";
    }
  };
  block.before(btn);
}
