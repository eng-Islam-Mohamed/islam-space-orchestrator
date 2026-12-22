import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';
import { headings, links, locales } from './scripts/languages.mjs';

const base = '/islam-space-orchestrator';
const repository = 'https://github.com/eng-Islam-Mohamed/islam-space-orchestrator';

const pages = (folder, names) => names.map((name) => `${folder}/${name}`);

export default defineConfig({
  site: 'https://eng-islam-mohamed.github.io',
  base,
  trailingSlash: 'always',
  markdown: { processor: unified({ rehypePlugins: [[links, { base }], headings] }) },
  integrations: [
    starlight({
      title: 'Islam Space Orchestrator',
      defaultLocale: 'root',
      locales,
      description: 'Check your code, see the fixes, and decide what is saved. The documentation of Islam Space Orchestrator.',
      logo: { src: './src/assets/mark.svg', alt: '' },
      favicon: '/favicon.svg',
      social: [{ icon: 'github', label: 'GitHub', href: repository }],
      editLink: { baseUrl: `${repository}/edit/main/website/` },
      lastUpdated: true,
      customCss: [
        '@fontsource-variable/space-grotesk',
        '@fontsource/ibm-plex-sans/400.css',
        '@fontsource/ibm-plex-sans/400-italic.css',
        '@fontsource/ibm-plex-sans/600.css',
        '@fontsource/ibm-plex-sans-arabic/arabic-400.css',
        '@fontsource/ibm-plex-sans-arabic/arabic-600.css',
        '@fontsource/ibm-plex-mono/400.css',
        './src/styles/docs.css',
      ],
      components: { SiteTitle: './src/components/SiteTitle.astro', MarkdownContent: './src/components/MarkdownContent.astro' },
      expressiveCode: { themes: ['github-dark-default', 'github-light-default'], styleOverrides: { borderRadius: '6px' } },
      sidebar: [
        { label: 'Get started', translations: { ar: 'ابدأ هنا', fr: 'Pour commencer' }, items: pages('start', ['what-is-it', 'install', 'first-analysis', 'ai-or-free']) },
        {
          label: 'Guides', translations: { ar: 'الأدلة', fr: 'Guides' },
          items: [
            { label: 'Check and fix', translations: { ar: 'الفحص والإصلاح', fr: 'Vérifier et corriger' }, items: pages('guides', ['open-project', 'fix-problems', 'check-security', 'read-results', 'run-tests']) },
            { label: 'Save', translations: { ar: 'الحفظ', fr: 'Enregistrer' }, items: pages('guides', ['save-fixes', 'undo-save', 'project-rules']) },
            { label: 'Create', translations: { ar: 'الإنشاء', fr: 'Créer' }, items: pages('guides', ['build-feature', 'write-code']) },
            { label: 'Go further', translations: { ar: 'للمزيد', fr: 'Aller plus loin' }, items: pages('guides', ['project-map', 'agent-plan', 'ci', 'vs-code', 'background']) },
          ],
        },
        { label: 'Reference', translations: { ar: 'المرجع', fr: 'Référence' }, items: pages('reference', ['commands', 'keys', 'settings', 'languages', 'score', 'messages', 'exit-codes', 'plan-file', 'limits']) },
        { label: 'How it works', translations: { ar: 'كيف يعمل', fr: 'Comment ça marche' }, items: pages('how-it-works', ['agents', 'saving', 'privacy', 'costs', 'storage']) },
        { label: 'Project', translations: { ar: 'المشروع', fr: 'Projet' }, items: pages('project', ['whats-new', 'questions', 'help']) },
      ],
    }),
  ],
});
