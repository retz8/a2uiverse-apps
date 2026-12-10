import eslint from '@eslint/js';
import angular from 'angular-eslint';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';
import svelte from 'eslint-plugin-svelte';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  {
    ignores: ['**/dist/**', '**/node_modules/**', '**/.venv/**', '**/*.d.ts', '.turbo/**'],
  },
  eslint.configs.recommended,
  ...tseslint.configs.recommended,
  {
    rules: {
      eqeqeq: ['error', 'always', {null: 'ignore'}],
      '@typescript-eslint/no-unused-vars': [
        'error',
        {
          argsIgnorePattern: '^_',
          varsIgnorePattern: '^_',
          caughtErrorsIgnorePattern: '^_',
        },
      ],
    },
  },
  {
    // Repo tooling run directly by node: not part of any package's build, so it has no
    // tsconfig lib to declare its environment.
    files: ['scripts/**/*.mjs'],
    languageOptions: {globals: globals.node},
  },
  {
    files: ['*/*-catalog/**/*.{ts,tsx}'],
    // Florin's catalog is Angular and Redletter's Svelte: each its own block below, with its
    // framework's rules.
    ignores: ['rates/rates-catalog/**', 'holidays/holidays-catalog/**'],
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs['recommended-latest'].rules,
      'react-refresh/only-export-components': ['warn', {allowConstantExport: true}],
    },
  },
  {
    files: ['rates/rates-catalog/**/*.ts'],
    extends: [...angular.configs.tsRecommended],
    processor: angular.processInlineTemplates,
  },
  {
    // Spartan UI's code, as its tool copies it in, names inputs after the attributes they mirror.
    files: ['rates/rates-catalog/libs/ui/**/*.ts'],
    rules: {'@angular-eslint/no-input-rename': 'off'},
  },
  {
    files: ['rates/rates-catalog/**/*.html'],
    extends: [...angular.configs.templateRecommended, ...angular.configs.templateAccessibility],
  },
  ...svelte.configs.recommended,
  {
    files: ['holidays/holidays-catalog/**/*.{svelte,svelte.ts}'],
    languageOptions: {
      globals: globals.browser,
      parserOptions: {parser: tseslint.parser, extraFileExtensions: ['.svelte']},
    },
  },
);
