// The practice exam: mixes the questions, and says what is right. practice.js draws it.
// To check the questions: node page/timed.js practice-exam.json
"use strict";
const Timed = (() => {
  const tasks = typeof Exam === "undefined" ? require("./exam.js") : Exam;
  const mixed = (list) => list.map((one) => [Math.random(), one]).sort(([a], [b]) => a - b).map(([, one]) => one);
  const all = (exam) => [...exam.tasks.map((task) => ({ id: task.slug, task, ...task })), ...exam.questions];
  const options = (one) => [...one.right, ...one.wrong];
  function start(exam, now) { // the tasks come first, as on the real exam
    return { since: now, at: 0, flags: [], order: [...exam.tasks.map((task) => task.slug), ...mixed(exam.questions.map((one) => one.id))],
      mix: Object.fromEntries(exam.questions.map((one) => [one.id, mixed(options(one).map((_, n) => n))])),
      answers: Object.fromEntries([...exam.tasks.map((task) => [task.slug, tasks.blank(task)]), ...exam.questions.map((one) => [one.id, []])]) };
  }
  const fits = (exam, sitting) => { const ids = all(exam).map((one) => one.id); return sitting.order.length === ids.length && sitting.order.every((id) => ids.includes(id)); };
  const answered = (one, answer) => (one.task ? tasks.filled(one.task, answer) : answer.length === one.right.length);
  function points(one, answer) { // a task counts for the part that is right, a question is right or wrong
    if (one.task) { const marks = tasks.marks(one.task, answer); return marks.filter((mark) => mark.ok).length / marks.length; }
    return answer.length === one.right.length && answer.every((n) => n < one.right.length) ? 1 : 0;
  }
  function result(exam, sitting, now) {
    const domains = Object.fromEntries(Object.keys(exam.domains).map((key) => [key, [0, 0]])), got = {};
    for (const one of all(exam)) { got[one.id] = points(one, sitting.answers[one.id]); domains[one.topic[0]][0] += got[one.id]; domains[one.topic[0]][1] += 1; }
    const right = Object.values(got).reduce((a, b) => a + b, 0), of = all(exam).length;
    return { ...sitting, when: now, seconds: Math.min(now - sitting.since, exam.minutes * 60), got, domains, right, of, percent: Math.floor(right / of * 100) };
  }
  function problems(exam) {
    const found = tasks.problems({ tasks: exam.tasks.map((task) => ({ ...task, topics: [task.topic] })) }), ids = all(exam).map((one) => one.id);
    if (new Set(ids).size !== ids.length) found.push("Two questions have the same id");
    for (const one of all(exam)) if (!exam.domains[one.topic?.[0]] || !one.sections) found.push(`${one.id}: has no topic or section`);
    for (const one of exam.questions) {
      if (!one.ask || !one.why) found.push(`${one.id}: has no question or no why`);
      if (new Set(options(one)).size !== options(one).length || one.wrong.length < 3) found.push(`${one.id}: has an answer twice, or too few`);
      if (one.right.length > 1 !== /\(Choose (two|three)\.\)$/.test(one.ask)) found.push(`${one.id}: must say how many answers to choose`);
    }
    return found;
  }
  return { all, options, start, fits, answered, points, result, problems };
})();
if (typeof module !== "undefined") {
  module.exports = Timed;
  if (require.main === module) {
    const exam = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8")), found = Timed.problems(exam);
    console.log(found.join("\n") || `${Timed.all(exam).length} questions, and nothing is wrong with their form.`);
    process.exitCode = found.length ? 1 : 0;
  }
}
