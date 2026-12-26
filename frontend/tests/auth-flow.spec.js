import { expect, test } from '@playwright/test';

test('public homepage loads with the DentCare identity', async ({ page }) => {
  const browserErrors = [];
  page.on('requestfailed', (request) => browserErrors.push(`Request failed: ${request.url()}`));
  page.on('pageerror', (error) => browserErrors.push(error.message));
  page.on('console', (message) => { if (message.type() === 'error') browserErrors.push(message.text()); });
  await page.route('**/api/**', (route) => route.fulfill({ status: 401, json: { success: false, error: 'Not signed in' } }));
  await page.goto('/');
  await expect(page.getByRole('link', { name: /dentcare/i }).first()).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole('link', { name: /sign in/i }).first()).toBeVisible({ timeout: 15_000 });
  await expect(page).toHaveTitle('DentCare | Dental care, clearly connected');
  await expect(page.getByRole('heading', { name: /Dental consultations.*Wapda Town/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Dr. Ayesha Irfan Sethi' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Book an appointment' }).first()).toBeVisible();
  await expect(page.locator('meta[name="description"]')).toHaveAttribute('content', /services/);
  expect(browserErrors).toEqual([]);
});

test('role selection opens the matching secure sign-in workspace', async ({ page }) => {
  await page.goto('/login');

  const roleChooser = page.getByRole('radiogroup', { name: 'Choose a sign-in role' });
  await expect(roleChooser).toBeVisible({ timeout: 15_000 });

  for (const role of ['Patient', 'Doctor', 'Admin']) {
    await page.getByRole('radio', { name: new RegExp(role, 'i') }).click();
    await expect(page.getByRole('heading', { name: 'Sign in as ' + role })).toBeVisible();
    await page.getByRole('button', { name: 'Change role' }).click();
    await expect(roleChooser).toBeVisible();
  }
});

for (const workspace of [
  { label: 'Doctor', role: 'dentist', path: '/doctor', blockedPath: '/admin' },
  { label: 'Admin', role: 'administrator', path: '/admin', blockedPath: '/doctor' },
]) {
  test(`${workspace.label} staff login opens its workspace and blocks another role`, async ({ page }) => {
    let signedIn = false;
    const account = {
      id: crypto.randomUUID(),
      name: `DentCare ${workspace.label}`,
      email: `pw-${crypto.randomUUID()}@example.com`,
      role: workspace.role,
      clinicId: crypto.randomUUID(),
      isActive: true,
      status: 'active',
    };
    await page.route('**/api/**', (route) => route.fulfill({ status: 200, json: { success: true, data: [] } }));
    await page.route('**/api/auth/me', (route) => route.fulfill({
      status: signedIn ? 200 : 401,
      json: signedIn ? { success: true, data: account } : { success: false, error: 'Not authorized to access this route' },
    }));
    await page.route('**/api/auth/staff/login', async (route) => {
      signedIn = true;
      await route.fulfill({ status: 200, json: { success: true, data: account } });
    });

    await page.goto('/login');
    await page.getByRole('radio', { name: new RegExp(workspace.label, 'i') }).click();
    await expect(page.getByRole('button', { name: 'Sign in securely' })).toBeEnabled();
    await page.getByLabel('Work email').fill(account.email);
    await page.getByLabel('Password', { exact: true }).fill(`${crypto.randomUUID()}${crypto.randomUUID()}`);
    await page.getByRole('button', { name: 'Sign in securely' }).click();
    await expect(page).toHaveURL(new RegExp(`${workspace.path.replace('/', '\\/')}$`));

    await page.goto(workspace.blockedPath);
    await expect(page).toHaveURL(/\/403$/);
  });
}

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

test('admin can save clinic hours and doctor leave', async ({ page }) => {
  let signedIn = false;
  let savedClinic;
  let savedDoctor;
  const doctorId = '60d5ec49f1b2c82e88a22222';
  const account = { id: '60d5ec49f1b2c82e88a11111', name: 'Clinic Admin', role: 'administrator', clinicId: '60d5ec49f1b2c82e88a67890' };
  const weeklyHours = Object.fromEntries(['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    .map(day => [day, day === 'sunday' ? { closed: true } : { open: '10:00', close: '18:00' }]));
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname;
    let data = [];
    let status = 200;
    if (path.endsWith('/auth/me')) { status = signedIn ? 200 : 401; data = signedIn ? account : null; }
    else if (path.endsWith('/auth/staff/login')) { signedIn = true; data = account; }
    else if (path.endsWith('/admin/clinic-settings')) {
      if (route.request().method() === 'PUT') savedClinic = route.request().postDataJSON();
      data = { name: 'Clinic', address: 'Lahore', phone: '03338393999', slotDurationMinutes: 30, weeklyHours, holidays: [] };
    } else if (path.endsWith('/admin/doctor-schedules')) data = [{ _id: doctorId, name: 'Doctor Test', availability: weeklyHours, leaveDates: [] }];
    else if (path.endsWith('/admin/doctor-schedules/' + doctorId)) savedDoctor = route.request().postDataJSON();
    await route.fulfill({ status, json: { success: status === 200, data } });
  });
  await page.goto('/login');
  await page.getByRole('radio', { name: /Admin/ }).click();
  await page.getByLabel('Work email').fill('admin@example.com');
  await page.getByLabel('Password', { exact: true }).fill('test-only-password');
  await page.getByRole('button', { name: 'Sign in securely' }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole('heading', { name: 'Clinic settings' })).toBeVisible();
  const monday = page.getByRole('group', { name: 'monday' });
  await monday.getByRole('button', { name: 'Add break' }).click();
  await page.getByRole('button', { name: 'Save clinic settings' }).click();
  await expect.poll(() => savedClinic?.weeklyHours?.monday?.breaks?.length).toBe(1);
  await page.getByLabel('Doctor', { exact: true }).selectOption(doctorId);
  await page.getByRole('button', { name: 'Add leave' }).locator('..').getByLabel('Date').fill('2030-06-03');
  await page.getByRole('button', { name: 'Add leave' }).click();
  await page.getByRole('button', { name: 'Save doctor schedule' }).click();
  await expect.poll(() => savedDoctor?.leaveDates).toEqual(['2030-06-03']);
});
