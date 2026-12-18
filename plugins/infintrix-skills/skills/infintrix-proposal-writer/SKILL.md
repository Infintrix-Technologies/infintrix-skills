---
name: infintrix-proposal-writer
description: Write client proposals for Infintrix Technologies (ERPNext implementation, support and maintenance, development, integrations, hosting). Use whenever asked to write, draft or update a proposal, quotation, statement of work or service agreement for Infintrix. Writes a markdown draft first; only after the user approves it, builds the branded PDF and editable Word file with the infintrix-brand skill.
---

# Infintrix proposal writer

Two stages, always in this order:

1. **Draft:** write the proposal as markdown and send it for review. No design work yet.
2. **Brand:** only after the user says it is approved, build the branded PDF and Word file from that exact markdown.

Never build the branded version before approval, even when the request asks for a PDF. If the user asks for the PDF up front, say you will send the markdown draft first. The user's explicit instructions in a request override this file.

## Depends on `infintrix-brand`

All visuals come from the `infintrix-brand` skill: logo, Geist and Geist Mono fonts, colours, the 50 degree slash device, contact details and voice. Load it before writing; its Voice section applies to the draft too.

`scripts/build_proposal.py` finds `infintrix-brand` by itself: `--brand-dir`, then `$INFINTRIX_BRAND_DIR`, then the sibling folder `../infintrix-brand` (where it lives in the infintrix-skills repo), then installed skill folders, and last a clone of https://github.com/Infintrix-Technologies/infintrix-skills.

## Files

- `reference/proposal-template.md`: the markdown structure the build script reads. Copy it for every new proposal.
- `reference/company-details.md`: Infintrix legal name, address, website, people and phone numbers to put on proposals.
- `reference/example-support-proposal.md`: a full approved proposal (ERPNext support and maintenance) to follow for tone, depth and terms.
- `scripts/build_proposal.py`: approved markdown to branded PDF, Word file and page previews.

## Stage 1: Draft

### 1. Pin the brief
Get, from the request or by asking (ask only for what is missing and cannot be defaulted):
- Client company name and address, exactly as the user gives them. A marketplace username (Fiverr, Upwork) is not a company name: never print it in the proposal.
- What is being sold: implementation, support and maintenance, development, integration, hosting, training.
- System context: ERPNext version, hosting, number of users, current status.
- Price, billing period and payment terms. **Never change an agreed price.**
- Who issues it: by default Infintrix Technologies LLC with the contact person from `company-details.md`.

Never invent client details, addresses, contacts, prices or numbers. Leave a clearly marked gap like `[CLIENT ADDRESS]` instead.

### 2. Write the markdown
Copy `reference/proposal-template.md` and fill it in. Keep its structure: the build script depends on it.
- The default section order is: executive summary, understanding of requirements, scope, allocation or deliverables, exclusions, service delivery terms, pricing and payment, terms and conditions, acceptance. Drop or rename sections that do not fit the deal.
- Plain, simple English that non-native readers follow: short sentences, no hype words (see `infintrix-brand` Voice).
- Put the currency on every price ("USD 720"), and add the line saying all prices are in USD when the client is outside the US.
- Make limits impossible to misread, e.g. "4 hours per month, not per day", "unused hours do not roll over", "response time is not resolution time".
- No unlimited support, no 24/7 promise and no fixed resolution times unless the user asks for them.
- Exclusions name what is quoted separately, with the hourly rate if one is agreed.
- Terms protect Infintrix: advance payment, no automatic renewal, fixed price per paid period, written approval for extra work, time records with a short dispute window, cancellation notice, no refund of a started period, onsite expenses and onsite time billed separately.

### 3. Send it for review
Save the file as `<Service> Proposal - <Client>.md` and send it with SendUserFile (display: render). In the reply:
- List every term or number you added that the user did not give, so they can confirm or remove it.
- Be honest about weak points in the deal: underpricing (work out the effective hourly rate), plans that give the client no reason to choose them, loopholes, marketplace fees or off-platform payment risk. Do not change the agreed terms yourself.
- Ask for changes or approval.

Apply each change to the markdown and send it again. Repeat until the user approves ("approved", "ok build it", "that's fine" in answer to the approval question).

## Stage 2: Brand (after approval)

1. Load `infintrix-brand` (if not loaded yet). Make sure the closing contact block and cover follow its contact rules (website on every closing piece, the phone numbers the user chose).
2. Build:
   ```bash
   python3 scripts/build_proposal.py "<Service> Proposal - <Client>.md" --out-dir <dir>
   ```
   It writes `<name>.pdf`, `<name>.docx` and `preview/page-N.jpg`. Needs pandoc, Chrome or Chromium, python-docx, beautifulsoup4 and Pillow (`pip install python-docx beautifulsoup4 pillow`).
3. **Look at every preview page** before sending. Check: no heading alone at the bottom of a page, no table or signature box split, no text under the slash band on the cover, numbers and prices match the approved markdown. If something is off, fix the markdown wording (shorter cell text, fewer words) or the CSS in the script, and rebuild. Never change approved content to fix layout without telling the user.
4. Send the PDF and the Word file with SendUserFile. Say in one line that the PDF is the version to send, and the Word file is for edits (it uses Arial, since Geist is rarely installed).
5. Page count: aim for 2 to 4 pages. If it runs longer, say so and suggest what could be cut; do not shrink the type.

## Markdown rules the build script reads

- Line 1: `# Title`. The next paragraph is the subtitle.
- The cover table: rows `| **Prepared for** | ... |`, `| **Prepared by** | ... |`, `| **Date** | ... |`, `| **Valid until** | ... |`. Use `<br>` between lines of an address. A `www.` line is shown in brand blue.
- Optional `<!-- eyebrow: /proposals/erpnext-support -->` near the top sets the small path above the title. Otherwise it is made from the title.
- A line with only `---` ends the cover. The **last** `---` line starts the closing contact block (first line bold company name, then address, website and email, phones; end lines with `<br>`).
- Sections are `## 01. Name`. Numbers are added if missing.
- `>` blockquote becomes a highlighted callout. Use it for the one key figure (e.g. the monthly hour allowance).
- Any table whose header cells all start with `For ` becomes the signature boxes. Cells look like `Name: ______` or `Name: Muqeet Mughal`.
- Lists with 7 or more short items are set in three columns.
