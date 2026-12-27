import { expect, test } from '@playwright/test';

test('production API routing ignores a localhost URL and preserves deployed API URLs', async ({ page }) => {
  await page.goto('/');
  const baseUrls = await page.evaluate(async () => {
    const { resolveApiBaseUrl } = await import('/src/services/api.js');
    return [
      resolveApiBaseUrl('http://localhost:8000/api', false),
      resolveApiBaseUrl('https://api.example.com/api', false),
      resolveApiBaseUrl('', false),
    ];
  });

  expect(baseUrls).toEqual(['/api', 'https://api.example.com/api', '/api']);
});

test('a stalled Clerk token lookup times out instead of blocking the workspace forever', async ({ page }) => {
  await page.goto('/');
  const errorCode = await page.evaluate(async () => {
    const { withAuthTimeout } = await import('/src/services/api.js');
    try {
      await withAuthTimeout(() => new Promise(() => {}), 25);
      return 'resolved';
    } catch (error) {
      return error.code;
    }
  });

  expect(errorCode).toBe('ETIMEDOUT');
});
