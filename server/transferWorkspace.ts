import 'dotenv/config';
import fs from 'node:fs';
import path from 'node:path';
import { accountByEmail } from './auth.ts';
import { store } from './store.ts';

const [previousOwner, email, ...extra] = process.argv.slice(2);
if (!previousOwner || !email || extra.length) {
  console.error('Usage: npm run auth:transfer-workspace -- <previous-owner-id|--unassigned> <local-account-email>');
  process.exit(1);
}
const account = accountByEmail(email);
if (!account) throw new Error('Create the destination account first.');
if (previousOwner === account.uid) throw new Error('The workspace already uses this account ID.');

const stateFile = path.join(path.resolve(process.env.CTF_STATE_DIR?.trim() || '.mirai-state'), 'state.json');
const backup = path.join(path.dirname(stateFile), 'state.before-account-transfer-' + Date.now() + '.json');
fs.copyFileSync(stateFile, backup, fs.constants.COPYFILE_EXCL);
const count = store.transferWorkspace(previousOwner === '--unassigned' ? null : previousOwner, account.uid);
console.log('Transferred %d records. Backup: %s', count, backup);
