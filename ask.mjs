import { documents } from './corpus.mjs';
import { answer, buildIndex } from './retrieval.mjs';

const question = process.argv.slice(2).join(' ').trim();
if (!question) {
  console.error('Usage: node ask.mjs "When do export download links expire?"');
  process.exitCode = 2;
} else {
  console.log(JSON.stringify(answer(buildIndex(documents), question), null, 2));
}
