// @ts-check

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'PeerSight',
  tagline: 'AI pre-review for academic papers',
  url: 'https://peersight-docs.vercel.app',
  baseUrl: '/',
  onBrokenLinks: 'throw',
  markdown: { hooks: { onBrokenMarkdownLinks: 'warn' } },
  i18n: { defaultLocale: 'en', locales: ['en'] },
  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: './sidebars.js',
          routeBasePath: '/',
        },
        blog: false,
        theme: {},
      }),
    ],
  ],
  themeConfig: {
    navbar: {
      title: 'PeerSight',
      items: [
        { type: 'docSidebar', sidebarId: 'docs', position: 'left', label: 'Docs' },
        { href: 'https://github.com/RAHAMNIabdelkaderseifelislem/PeerSight', label: 'GitHub', position: 'right' },
      ],
    },
    footer: {
      style: 'dark',
      copyright: `Copyright © 2025 AbdElKader Seif El Islem Rahmani. MIT License.`,
    },
  },
};

module.exports = config;
