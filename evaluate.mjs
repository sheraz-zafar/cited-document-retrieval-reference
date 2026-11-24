import { documents } from './corpus.mjs';
import { answer, buildIndex, retrieve } from './retrieval.mjs';

const index = buildIndex(documents);
const cases = [
  ['Within how many calendar days must refund requests be submitted?', 'refunds#1'],
  ['Where are refunds issued?', 'refunds#2'],
  ['When do export download links expire?', 'exports#1'],
  ['Who can create account exports?', 'exports#2'],
  ['How quickly are critical incidents acknowledged?', 'incidents#1'],
  ['Where is the official location for status updates?', 'incidents#2'],
  ['Who approves international travel expenses?', null],
  ['Do refund requests cover hotel bookings?', null],
];
const rows = cases.map(([question, expected]) => ({
  question, expected, top: retrieve(index, question, 1)[0]?.citation ?? null,
  answer: answer(index, question).citations[0]?.id ?? null,
}));
const supported = rows.filter(row => row.expected);
const unsupported = rows.filter(row => !row.expected);
console.log(JSON.stringify({
  hitAt1: supported.filter(row => row.top === row.expected).length / supported.length,
  answerCitationAccuracy: supported.filter(row => row.answer === row.expected).length / supported.length,
  abstentionRate: unsupported.filter(row => !row.answer).length / unsupported.length,
  rows,
}, null, 2));
if (rows.some(row => row.answer !== row.expected || (row.expected && row.top !== row.expected))) {
  process.exitCode = 1;
}
