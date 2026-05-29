import { FlatCompat } from "@eslint/eslintrc";
import { dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const compat = new FlatCompat({
  baseDirectory: __dirname
});

export default [
  // TODO: Replace with the project lint standard once the first UI components exist.
  ...compat.extends("next/core-web-vitals", "next/typescript")
];
