/**
 * The Basis transcoder builds its bindings with `new Function(…)`. The site forbids that (`script-src` without 'unsafe-eval', `infra/Caddyfile`): its workers died at once, no
 * compressed texture ever came, and `KTX2Loader` waited for ever, so the JPG did not come either. Seen only online, for `next dev` and `next start` send no such rule.
 * Here the two builders are written as plain closures that do the same thing, as Emscripten does with `-sDYNAMIC_EXECUTION=0`.
 *   node apps/web/scripts/basis-no-eval.mjs   (again, harmless: a file already done is left alone; `encode-ktx2.mjs` runs it on each new copy)
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const MARK = '/* no code from strings: scripts/basis-no-eval.mjs */';

const INVOKER = `${MARK}
    var destructorOf = argTypes.map((type) => type && type.destructorFunction);
    var invokerFn = function (...given) {
      if (given.length !== argCount - 2) {
        throwBindingError('function ' + humanName + ' called with ' + given.length + ' arguments, expected ' + (argCount - 2));
      }
      var destructors = needsDestructorStack ? [] : null;
      var wired = [cppTargetFunc];
      if (isClassMethodFunc) wired.push(argTypes[1]['toWireType'](destructors, this));
      for (var i = 0; i < argCount - 2; ++i) wired.push(argTypes[i + 2]['toWireType'](destructors, given[i]));
      var rv = cppInvokerFunc(...wired);
      if (needsDestructorStack) {
        runDestructors(destructors);
      } else {
        var first = isClassMethodFunc ? 1 : 2;
        for (var i = first; i < argCount; ++i) {
          if (destructorOf[i] !== null) destructorOf[i](wired[i - first + 1]);
        }
      }
      if (returns) return argTypes[0]['fromWireType'](rv);
    };
`;

const METHOD = `${MARK}
      var invokerFunction = function (obj, func, destructorsRef, args) {
        var offset = 0;
        var given = types.map((type) => {
          var value = type.readValueFromPointer(args + offset);
          offset += type['argPackAdvance'];
          return value;
        });
        var rv = kind === /* CONSTRUCTOR */ 1 ? new func(...given) : kind === /* FUNCTION */ 0 ? func.call(obj, ...given) : func.call(...given);
        if (!retType.isVoid) return emval_returnValue(retType, destructorsRef, rv);
      };
`;

/** The transcoder without code made from strings (pure). Throws when the file is not the one this was written for (basis_universal v1.60). */
export function withoutEval(source) {
  if (source.includes(MARK)) return source;
  const cut = (text, from, to, instead) => {
    const a = text.indexOf(from);
    const b = text.indexOf(to, a);
    if (a < 0 || b < 0 || text.indexOf(from, a + 1) >= 0) throw new Error(`this transcoder is another one: look for "${from.trim()}" and write its closure again`);
    return text.slice(0, a) + instead + text.slice(b + to.length);
  };
  let out = cut(source, '    // Builld the arguments that will be passed into the closure around the invoker\n', 'var invokerFn = newFunc(Function, args)(...closureArgs);\n', `    ${INVOKER}`);
  out = cut(out, '      var functionBody =\n        `return function (obj, func, destructorsRef, args) {\\n`;\n', 'var invokerFunction = newFunc(Function, params)(...args);\n', `      ${METHOD}`);
  if (/newFunc\(Function/.test(out)) throw new Error('code from strings is left in the transcoder');
  return out;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const file = new URL('../public/basis/basis_transcoder.js', import.meta.url);
  writeFileSync(file, withoutEval(readFileSync(file, 'utf8')));
  console.log('public/basis/basis_transcoder.js: no code from strings');
}
