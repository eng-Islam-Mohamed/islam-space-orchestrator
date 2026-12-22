import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';

const base = '/islam-space-orchestrator';
const repository = 'https://github.com/eng-Islam-Mohamed/islam-space-orchestrator';

// Pages link to each other as /guides/save-fixes/. This adds the site's base path, so the address can change in one place.
function linkBase() {
  const walk = (node) => {
    const href = node.properties?.href;
    if (typeof href === 'string' && href.startsWith('/') && !href.startsWith('//') && !href.startsWith(base + '/')) {
      node.properties.href = base + href;
    }
    node.children?.forEach(walk);
  };
  return walk;
}

const pages = (folder, names) => names.map((name) => `${folder}/${name}`);

export default defineConfig({
  site: 'https://eng-islam-mohamed.github.io',
  base,
  trailingSlash: 'always',
  markdown: { processor: unified({ rehypePlugins: [linkBase] }) },
  integrations: [
    starlight({
      title: 'Islam Space Orchestrator',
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
        '@fontsource/ibm-plex-mono/400.css',
        './src/styles/docs.css',
      ],
      components: { SiteTitle: './src/components/SiteTitle.astro', MarkdownContent: './src/components/MarkdownContent.astro' },
      expressiveCode: { themes: ['github-dark-default', 'github-light-default'], styleOverrides: { borderRadius: '6px' } },
      sidebar: [
        { label: 'Get started', items: pages('start', ['what-is-it', 'install', 'first-analysis', 'ai-or-free']) },
        {
          label: 'Guides',
          items: [
            { label: 'Check and fix', items: pages('guides', ['open-project', 'fix-problems', 'check-security', 'read-results', 'run-tests']) },
            { label: 'Save', items: pages('guides', ['save-fixes', 'undo-save', 'project-rules']) },
            { label: 'Create', items: pages('guides', ['build-feature', 'write-code']) },
            { label: 'Go further', items: pages('guides', ['project-map', 'agent-plan', 'ci', 'vs-code', 'background']) },
          ],
        },
        { label: 'Reference', items: pages('reference', ['commands', 'keys', 'settings', 'languages', 'score', 'messages', 'exit-codes', 'plan-file', 'limits']) },
        { label: 'How it works', items: pages('how-it-works', ['agents', 'saving', 'privacy', 'costs', 'storage']) },
        { label: 'Project', items: pages('project', ['whats-new', 'questions', 'help']) },
      ],
    }),
  ],
});
