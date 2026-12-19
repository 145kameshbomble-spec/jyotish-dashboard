// The API returns every narrative string as a `<field>_en` / `<field>_hi` pair
// (enforced by backend/tests/test_bilingual.py), so the UI just picks the active one.
export function pick(node: any, field: string, locale: string) {
  if (!node) return undefined;
  return locale === "hi" ? node[`${field}_hi`] ?? node[`${field}_en`] : node[`${field}_en`];
}

export function pickList(node: any, field: string, locale: string): string[] {
  return pick(node, field, locale) || [];
}
