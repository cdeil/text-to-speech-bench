import { defineConfig } from "vite-plus";

export default defineConfig({
  fmt: { ignorePatterns: ["dist/**", "site/data/**", "**/*.md", "site/licenses/**"], printWidth: 108 },
  lint: { ignorePatterns: ["dist/**"] },
});
