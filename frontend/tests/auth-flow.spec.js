import { expect, test } from '@playwright/test';

test('public homepage loads with the DentCare identity', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('link', { name: /dentcare/i }).first()).toBeVisible();
  await expect(page.getByRole('link', { name: /login/i }).first()).toBeVisible();
});

test('role selection opens the matching secure sign-in workspace', async ({ page }) => {
  await page.goto('/login');

  const roleChooser = page.getByRole('radiogroup', { name: 'Choose a sign-in role' });
  await expect(roleChooser).toBeVisible();

  for (const role of ['Patient', 'Doctor', 'Receptionist', 'Admin']) {
    await page.getByRole('radio', { name: new RegExp(role, 'i') }).click();
    await expect(page.getByText(role, { exact: true }).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Welcome back', exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Change role' }).click();
    await expect(roleChooser).toBeVisible();
  }
});

test('workspace API failures show a clear recovery message', async ({ page }) => {
  await page.goto('/');
  const messages = await page.evaluate(async () => {
    const { getApiErrorMessage } = await import('/src/services/api.js');
    return {
      expired: getApiErrorMessage({ response: { status: 401 } }),
      denied: getApiErrorMessage({ response: { status: 403 } }),
      unavailable: getApiErrorMessage({ response: { status: 503 } }),
      network: getApiErrorMessage({ message: 'Network Error' }),
    };
  });
  expect(messages.expired).toContain('sign in again');
  expect(messages.denied).toContain('does not have access');
  expect(messages.unavailable).toContain('temporarily unavailable');
  expect(messages.network).toContain('Cannot reach the server');
});
