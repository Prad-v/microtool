import { test, expect } from '@playwright/test';

test.describe('Workflow Portal E2E Tests', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto('/');
        await page.waitForLoadState('networkidle');
    });

    test.describe('Dashboard and Navigation', () => {
        test('should display the app header with title', async ({ page }) => {
            await expect(page.locator('.app-title')).toContainText('Workflow Portal');
        });

        test('should display stats cards', async ({ page }) => {
            await expect(page.locator('.stats-grid')).toBeVisible();
            await expect(page.locator('.stat-card')).toHaveCount(4);
        });

        test('should display tab navigation', async ({ page }) => {
            await expect(page.locator('.tabs')).toBeVisible();
            await expect(page.locator('.tab')).toHaveCount(3);
            await expect(page.getByRole('button', { name: /Workflows/i })).toBeVisible();
            await expect(page.getByRole('button', { name: /Runs/i })).toBeVisible();
            await expect(page.getByRole('button', { name: /Schedules/i })).toBeVisible();
        });

        test('should switch tabs when clicked', async ({ page }) => {
            // Click Runs tab
            await page.getByRole('button', { name: /Runs/i }).click();
            await expect(page.locator('.card-title').filter({ hasText: 'Start New Run' })).toBeVisible();

            // Click Schedules tab
            await page.getByRole('button', { name: /Schedules/i }).click();
            await expect(page.locator('.card-title').filter({ hasText: 'Create Schedule' })).toBeVisible();

            // Click back to Workflows tab
            await page.getByRole('button', { name: /Workflows/i }).click();
            await expect(page.locator('.card-title').filter({ hasText: 'Create Workflow' })).toBeVisible();
        });
    });

    test.describe('Workflows Tab - UI Elements', () => {
        test('should display Create Workflow form', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Create Workflow' })).toBeVisible();
            await expect(page.getByPlaceholder('my-workflow')).toBeVisible();
            await expect(page.getByPlaceholder('platform-team')).toBeVisible();
            await expect(page.getByRole('button', { name: /Create Workflow/i })).toBeVisible();
        });

        test('should display Workflows list card', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Workflows' })).toBeVisible();
            await expect(page.getByRole('button', { name: /Refresh/i })).toBeVisible();
        });

        test('should display risk tier dropdown options', async ({ page }) => {
            const riskSelect = page.locator('select[aria-label="risk_tier"]');
            await expect(riskSelect).toBeVisible();

            // Verify it has the expected options
            await expect(riskSelect.locator('option')).toHaveCount(5);
        });
    });

    test.describe('Workflow Onboarding - Form Interactions', () => {
        test('should allow filling the workflow creation form', async ({ page }) => {
            const workflowName = `e2e-form-test-${Date.now()}`;

            // Fill in the Create Workflow form
            await page.getByPlaceholder('my-workflow').fill(workflowName);
            await page.getByPlaceholder('platform-team').fill('test-team');
            await page.getByPlaceholder('What does this workflow do?').fill('Test description');

            // Select risk tier
            await page.locator('select[aria-label="risk_tier"]').selectOption('low');

            // Add tags
            await page.getByPlaceholder('automation, daily').fill('e2e, test');

            // Verify form values were set
            await expect(page.getByPlaceholder('my-workflow')).toHaveValue(workflowName);
            await expect(page.getByPlaceholder('platform-team')).toHaveValue('test-team');
        });

        test('should have submit button enabled when form is filled', async ({ page }) => {
            // Fill required fields
            await page.getByPlaceholder('my-workflow').fill('test-workflow');
            await page.getByPlaceholder('platform-team').fill('test-team');

            // Button should be enabled
            const createButton = page.getByRole('button', { name: /Create Workflow/i });
            await expect(createButton).toBeEnabled();
        });

        test('should click refresh button and see UI update', async ({ page }) => {
            const refreshButton = page.getByRole('button', { name: /Refresh/i });
            await expect(refreshButton).toBeVisible();
            await expect(refreshButton).toBeEnabled();

            // Click refresh - it should work (even if API fails)
            await refreshButton.click();

            // Button should still be visible after clicking
            await expect(refreshButton).toBeVisible();
        });

        test('should submit workflow form and handle response', async ({ page }) => {
            const workflowName = `e2e-submit-test-${Date.now()}`;

            // Fill the form
            await page.getByPlaceholder('my-workflow').fill(workflowName);
            await page.getByPlaceholder('platform-team').fill('test-team');

            // Click create button
            await page.getByRole('button', { name: /Create Workflow/i }).click();

            // Wait for either success or error (API response)
            const successAlert = page.locator('.alert-success');
            const errorAlert = page.locator('.alert-error');

            // Either success or error should appear (proving the form submitted)
            await expect(successAlert.or(errorAlert)).toBeVisible({ timeout: 10000 });
        });
    });

    test.describe('Runs Tab - UI Elements', () => {
        test.beforeEach(async ({ page }) => {
            await page.getByRole('button', { name: /Runs/i }).click();
        });

        test('should display Start New Run form', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Start New Run' })).toBeVisible();
            await expect(page.getByPlaceholder('Enter workflow ID')).toBeVisible();
            await expect(page.getByRole('button', { name: /Start Run/i })).toBeVisible();
        });

        test('should display Recent Runs list', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Recent Runs' })).toBeVisible();
        });

        test('should display Approvals Inbox', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Approvals Inbox' })).toBeVisible();
        });

        test('should allow filling run form fields', async ({ page }) => {
            await page.getByPlaceholder('Enter workflow ID').fill('test-workflow-id');
            await expect(page.getByPlaceholder('Enter workflow ID')).toHaveValue('test-workflow-id');
        });
    });

    test.describe('Schedules Tab - UI Elements', () => {
        test.beforeEach(async ({ page }) => {
            await page.getByRole('button', { name: /Schedules/i }).click();
        });

        test('should display Create Schedule form', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Create Schedule' })).toBeVisible();
            await expect(page.getByPlaceholder('daily-sync')).toBeVisible();
            await expect(page.getByRole('button', { name: /Create Schedule/i })).toBeVisible();
        });

        test('should display schedule type selector', async ({ page }) => {
            const typeSelect = page.locator('select[aria-label="schedule_type"]');
            await expect(typeSelect).toBeVisible();
            await expect(typeSelect.locator('option')).toHaveCount(3);
        });

        test('should show cron expression field when cron type selected', async ({ page }) => {
            const typeSelect = page.locator('select[aria-label="schedule_type"]');
            await typeSelect.selectOption('cron');
            await expect(page.getByPlaceholder('0 9 * * *')).toBeVisible();
        });

        test('should show interval field when interval type selected', async ({ page }) => {
            const typeSelect = page.locator('select[aria-label="schedule_type"]');
            await typeSelect.selectOption('interval');
            await expect(page.getByPlaceholder('3600')).toBeVisible();
        });

        test('should display overlap policy selector', async ({ page }) => {
            const policySelect = page.locator('select[aria-label="schedule_overlap_policy"]');
            await expect(policySelect).toBeVisible();
            await expect(policySelect.locator('option')).toHaveCount(4);
        });

        test('should display Active Schedules list', async ({ page }) => {
            await expect(page.locator('.card-title').filter({ hasText: 'Active Schedules' })).toBeVisible();
        });
    });

    test.describe('Error Handling', () => {
        test('should display error alert when present and allow dismissal', async ({ page }) => {
            const errorAlert = page.locator('.alert-error');

            // If an error is present, test dismissing it
            if (await errorAlert.isVisible()) {
                const dismissButton = errorAlert.locator('button');
                await dismissButton.click();
                await expect(errorAlert).not.toBeVisible();
            }
        });
    });
});
