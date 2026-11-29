import { expect, test } from '@playwright/test'

test('a shared case URL explains denial and shows evidence without an API', async ({ page }) => {
  const apiCalls: string[] = []
  await page.route('**/api/**', (route) => {
    apiCalls.push(route.request().url())
    return route.abort()
  })
  await page.goto('./#explicit-denial')
  await expect(page.getByRole('heading', { name: 'Trace an explicit deny' })).toBeVisible()
  await page.getByLabel('Request', { exact: true }).selectOption('1')

  await expect(page.locator('.panel').first().getByText('Allowed', { exact: true })).toBeVisible()
  const after = page.locator('.panel').last()
  await expect(after.getByText('Explicit deny', { exact: true })).toBeVisible()
  await after.getByRole('button', { name: /DenyPrivate/ }).click()
  await expect(after.getByText('identity[0].Statement[1]', { exact: true })).toBeVisible()
  await expect(after.locator('.evidence pre')).toContainText('"Effect": "Deny"')

  await page.getByRole('link', { name: 'Find a grant outside the boundary' }).click()
  await expect(page).toHaveURL(/#direct-user-grant$/)
  await expect(page.getByRole('heading', { name: 'Find a grant outside the boundary' })).toBeVisible()
  await page.getByLabel('Request', { exact: true }).selectOption('1')
  await expect(page.locator('.panel').last().getByText('Implicit deny', { exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Scenario workbench' })).toHaveCount(0)
  expect(apiCalls).toEqual([])
})
