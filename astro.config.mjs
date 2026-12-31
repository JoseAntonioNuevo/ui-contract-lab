import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://ui-lab.josenuevo.dev",
  output: "static",
  trailingSlash: "always",
  build: { inlineStylesheets: "never" },
});
