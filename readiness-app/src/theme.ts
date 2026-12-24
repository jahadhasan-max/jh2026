import { defineTheme } from '@astryxdesign/core/theme';

// Brand ink, paper and the "done" mint from the ad. Tuples are [light, dark].
export const brand = defineTheme({
  name: 'ai-is-the-business',
  typography: { scale: { base: 16, ratio: 1.22 }, body: { family: 'Inter Variable', fallbacks: 'Inter, system-ui, sans-serif' }, heading: { family: 'Inter Variable', fallbacks: 'Inter, system-ui, sans-serif' } },
  radius: { base: 6, multiplier: 1 },
  tokens: {
    '--size-element-md': '44px',
    '--size-element-lg': '50px',
    '--color-accent': ['#12352a', '#7df0b2'],
    '--color-on-accent': ['#fffef8', '#0b2219'],
    '--color-text-accent': ['#12603f', '#7df0b2'],
    '--color-background-body': ['#f7f5ed', '#0c1512'],
    '--color-background-surface': ['#fffef8', '#13201b'],
    '--color-background-card': ['#fffef8', '#13201b'],
    '--color-background-muted': ['#ebe8db', '#1c2d26'],
    '--color-text-primary': ['#12241d', '#eef5ef'],
    '--color-text-secondary': ['#4d6056', '#a5b8ad'],
    '--color-border': ['#dcd9ca', '#26392f'],
    '--color-border-emphasized': ['#8b978c', '#668073'],
  },
});
