import eslint from '@eslint/js';
import angular from 'angular-eslint';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';
import svelte from 'eslint-plugin-svelte';
import tseslint from 'typescript-eslint';
import vue from 'eslint-plugin-vue';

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
    // Florin's catalog is Angular, Redletter's Svelte and Gazetteer's Vue: each its own block
    // below, with its framework's rules.
    ignores: ['rates/rates-catalog/**', 'holidays/holidays-catalog/**', 'places/places-catalog/**'],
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
  ...vue.configs['flat/essential'].map(config => ({
    ...config,
    files: ['places/places-catalog/**/*.vue'],
  })),
  {
    files: ['places/places-catalog/**/*.vue'],
    languageOptions: {
      globals: globals.browser,
      parserOptions: {parser: tseslint.parser, extraFileExtensions: ['.vue']},
    },
    // A component is named for its catalog entry, such as List; the host gives its element's tag.
    rules: {'vue/multi-word-component-names': 'off'},
  },
);
