const stopWords = new Set('a an are at be can do does for how i in is it me of on or should the they to what when where which who with you'.split(' '));

function tokens(text) {
  return (text.toLowerCase().match(/[a-z0-9]+/g) ?? [])
    .filter(token => !stopWords.has(token));
}

function vector(text, weights) {
  const result = new Map();
  for (const token of tokens(text)) {
    if (weights.has(token)) result.set(token, (result.get(token) ?? 0) + weights.get(token));
  }
  const norm = Math.hypot(...result.values());
  for (const [token, value] of result) result.set(token, value / norm);
  return result;
}

export function buildIndex(documents) {
  const ids = new Set();
  const chunks = [];
  for (const { id, text } of documents) {
    if (typeof id !== 'string' || !/^[a-z0-9-]+$/.test(id) || ids.has(id) || typeof text !== 'string') {
      throw new Error('Documents require unique lowercase IDs and text');
    }
    ids.add(id);
    // Paragraph boundaries preserve coherent, directly quotable passages.
    const paragraphs = text.split(/\r?\n\s*\r?\n/).map(part => part.trim()).filter(Boolean);
    for (const [position, paragraph] of paragraphs.entries()) {
      if (paragraph.length > 800) throw new Error('Split paragraphs longer than 800 characters');
      chunks.push({ source: id, citation: id + '#' + (position + 1), text: paragraph });
    }
  }
  const frequency = new Map();
  for (const chunk of chunks) {
    for (const token of new Set(tokens(chunk.text))) {
      frequency.set(token, (frequency.get(token) ?? 0) + 1);
    }
  }
  const weights = new Map([...frequency].map(([token, count]) =>
    [token, 1 + Math.log((chunks.length + 1) / (count + 1))]));
  return { weights, entries: chunks.map(chunk => ({ chunk, embedding: vector(chunk.text, weights) })) };
}

export function retrieve(index, question, limit = 3) {
  if (typeof question !== 'string' || question.length > 500 || !Number.isInteger(limit) || limit < 1 || limit > 20) {
    throw new Error('Use a question of at most 500 characters and a result limit of 1–20');
  }
  const query = vector(question, index.weights);
  return index.entries.map(({ chunk, embedding }) => ({
    ...chunk,
    score: [...query].reduce((sum, [token, value]) => sum + value * (embedding.get(token) ?? 0), 0),
  })).filter(hit => hit.score > 0)
    .sort((a, b) => b.score - a.score || a.citation.localeCompare(b.citation))
    .slice(0, limit);
}

const refusal = () => ({ status: 'insufficient_evidence', answer: 'The indexed sources do not provide enough evidence.', citations: [] });

export function answer(index, question) {
  const [candidate, runnerUp] = retrieve(index, question, 2);
  if (!candidate || candidate.score < 0.37 || candidate.score - (runnerUp?.score ?? 0) < 0.05) return refusal();
  const terms = new Set(tokens(question));
  const evidence = new Set(tokens(candidate.text));
  const overlap = [...terms].filter(term => evidence.has(term)).length;
  if (overlap < 2 || overlap / terms.size < 0.6) return refusal();
  // The generator copies evidence as data; it has no model, tools, or instruction execution.
  return {
    status: 'answered',
    answer: candidate.text,
    citations: [{ id: candidate.citation, document: candidate.source, excerpt: candidate.text }],
  };
}
