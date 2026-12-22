import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

const own = ['site.version', 'site.picture', 'run.title', 'run.line', 'run.discount', 'run.empty', 'run.page', 'run.cart', 'run.stock', 'run.total', 'run.changes', 'run.caption'] as const;
const words = Object.fromEntries(own.map((key) => [key, z.string().optional()])) as Record<(typeof own)[number], z.ZodOptional<z.ZodString>>;

export const collections = {
  docs: defineCollection({ loader: docsLoader(), schema: docsSchema() }),
  i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema({ extend: z.object(words) }) }),
};
