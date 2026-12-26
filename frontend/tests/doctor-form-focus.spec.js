import { expect, test } from '@playwright/test';

for (const form of [
  { path: '/patients', open: 'Add patient', field: 'First name', next: 'Last name' },
  { path: '/xray-vault', open: 'Upload X-Ray', field: 'Findings', next: 'Notes' },
]) {
  test(`${form.open} keeps focus while typing`, async ({ page }) => {
    const doctor = { id: crypto.randomUUID(), name: 'Test Doctor', role: 'dentist', clinicId: 'test', isActive: true };
    await page.route('**/api/**', (route) => route.fulfill({ status: 200, json: { success: true, data: [] } }));
    await page.route('**/api/auth/me', (route) => route.fulfill({ status: 200, json: { success: true, data: doctor } }));
    await page.goto(form.path);
    await page.getByRole('button', { name: form.open, exact: true }).first().click();
    const dialog = page.getByRole('dialog');
    const field = dialog.getByLabel(new RegExp(form.field, 'i'));
    await field.click();
    await field.pressSequentially('Sample text');
    await expect(field).toHaveValue('Sample text');
    await expect(field).toBeFocused();
    const next = dialog.getByLabel(new RegExp(form.next, 'i'));
    await next.click();
    await next.pressSequentially('More text');
    await expect(next).toHaveValue('More text');
    await expect(next).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
  });
}
