#!/bin/sh
# Build a small throwaway git repo with realistic problems, so the skills that
# read git history have something to find. Usage: sh examples/make_demo_repo.sh DIR
set -e
dir=${1:?usage: make_demo_repo.sh DIR}
[ -e "$dir" ] && { echo "error: $dir already exists" >&2; exit 2; }
skills=$(cd "$(dirname "$0")/../skills" && pwd)
mkdir -p "$dir/src" "$dir/test" && cd "$dir"
git init -q -b main
git config user.name "Ada Example"
git config user.email "ada@example.com"
git config commit.gpgsign false
save() { git add -A && git commit -q -m "$1"; }

cat > package.json <<'X'
{ "name": "trail-shop", "version": "1.4.0", "type": "module",
  "scripts": { "start": "node src/server.js", "test": "node --test" } }
X
echo "MIT" > LICENSE
echo "# Trail shop" > README.md
printf 'node_modules/\ncoverage/\n' > .gitignore
cat > src/money.js <<'X'
export const cents = (euros) => Math.round(euros * 100);
export const format = (c) => `€${(c / 100).toFixed(2)}`;
X
cat > src/cart.js <<'X'
import { cents } from "./money.js";

export function total(items) {
  return items.reduce((sum, i) => sum + cents(i.price) * i.count, 0);
}
X
cat > src/shipping.js <<'X'
import { cents } from "./money.js";

export function shipping(totalCents, country) {
  if (totalCents >= cents(50)) return 0;
  return country === "DE" ? cents(4.9) : cents(12.9);
}
X
cat > src/server.js <<'X'
import http from "node:http";
import { total } from "./cart.js";
import { shipping } from "./shipping.js";
import { format } from "./money.js";

http.createServer((req, res) => {
  const t = total([{ price: 19.9, count: 2 }]);
  res.end(format(t + shipping(t, "DE")));
}).listen(3000);
X
cat > test/cart.test.js <<'X'
import test from "node:test";
import assert from "node:assert/strict";
import { total } from "../src/cart.js";

test("adds up prices", () => assert.equal(total([{ price: 1.5, count: 2 }]), 300));
X
save "feat: shop with cart and shipping"

# A key that was "removed" in the next commit. Assembled here so that no
# scanner mistakes this file for a leak.
printf 'export const storage = { id: "%s%s" };\n' "AKIA" "Z7QHTRAILSHOPDEM" > src/config.js
save "chore: photo uploads"
echo 'export const storage = { id: process.env.STORAGE_KEY };' > src/config.js
save "fix: read storage key from the environment"

cat > AGENTS.md <<'X'
# Trail shop

- Run `npm run test` before every commit, and `npm run lint` to check style.
- Prices are integers in cents. Convert only in `src/money.js`.
- Checkout logic lives in `src/checkout.js`.
X
python3 "$skills/decision-record/scripts/adr.py" new "Store prices as integer cents" > /dev/null
python3 "$skills/decision-record/scripts/adr.py" new "Keep carts in the browser" > /dev/null
python3 "$skills/decision-record/scripts/adr.py" new "Keep carts on the server" --supersedes 2 > /dev/null
sed 's/^- Status: proposed/- Status: accepted/' docs/decisions/0001-*.md > .tmp && mv .tmp docs/decisions/0001-store-prices-as-integer-cents.md
save "docs: agent instructions and decisions"
git tag v1.4.0

sed 's/cents(50)/cents(40)/' src/shipping.js > .tmp && mv .tmp src/shipping.js
save "feat(shipping): free delivery from 40 euros (#31)"
sed 's/toFixed(2)}/toFixed(2).replace(".", ",")}/' src/money.js > .tmp && mv .tmp src/money.js
save "fix(money): show a decimal comma (#34)

Fixes #29"
sed 's/export function total(items)/export function total(items = [])/' src/cart.js > .tmp && mv .tmp src/cart.js
save "fix: empty cart no longer crashes the page"
sed 's/country === "DE"/["DE", "AT"].includes(country)/' src/shipping.js > .tmp && mv .tmp src/shipping.js
save "feat(shipping)!: country must be a two-letter code (#36)

BREAKING CHANGE: pass \"DE\", not \"Germany\", to shipping()."
save_noop() { git commit -q --allow-empty -m "$1"; }
save_noop "ci: cache node modules"

git checkout -q -b discount-codes
cat >> src/cart.js <<'X'

export function discount(totalCents, code) {
  if (code === "TRAIL10") {
    return Math.round(totalCents * 0.9);
  }
  if (code.startsWith("GIFT-")) {
    const value = Number(code.slice(5));
    return totalCents - cents(value);
  }
  return totalCents;
}
X
cat >> test/cart.test.js <<'X'

import { discount } from "../src/cart.js";
test("TRAIL10 takes ten percent off", () => assert.equal(discount(1000, "TRAIL10"), 900));
X
save "feat(cart): discount codes"
echo "built $dir on branch discount-codes"
