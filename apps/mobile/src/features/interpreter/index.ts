/**
 * Interpreter feature barrel — "Ask Astrova" free-form question answering.
 *
 *   import { createInterpreter, type AstrologyAnswer } from '@/features/interpreter';
 *
 *   const interpreter = createInterpreter();            // offline, authoritative
 *   const answer = await interpreter.answer(question, chart, context);
 *
 * Pass a cloud transport to enable optional rewording while keeping the offline
 * engine authoritative:
 *
 *   const interpreter = createInterpreter({ cloud: myTransport });
 *
 * The selector is local-first by design: with no transport it returns the pure
 * offline interpreter; with one it returns the cloud adapter, which still runs
 * the offline engine first and only lets the cloud rephrase the result.
 */
import { LocalAstrologyInterpreter } from './local';
import { CloudAstrologyInterpreter, type CloudInterpreterTransport } from './cloud';
import type { AstrologyInterpreter } from './types';

export type {
  AstrologyInterpreter,
  AstrologyAnswer,
  AnswerSection,
  AnswerRouting,
  ConversationContext,
} from './types';
export { LocalAstrologyInterpreter } from './local';
export {
  CloudAstrologyInterpreter,
  type CloudInterpreterTransport,
  type CloudRewordRequest,
  type CloudRewordResult,
} from './cloud';
export { composeAnswer, AREA_FOLLOWUPS } from './compose';

/** Options for {@link createInterpreter}. */
export interface InterpreterOptions {
  /**
   * Optional cloud transport. When provided, answers are computed offline first
   * and then reworded by the cloud (facts unchanged); when omitted or null, the
   * interpreter is purely offline.
   */
  cloud?: CloudInterpreterTransport | null;
}

/**
 * Local-first interpreter selector. Returns the offline interpreter unless a
 * cloud transport is supplied, in which case the cloud adapter wraps it (still
 * offline-authoritative, cloud-reworded).
 */
export function createInterpreter(options?: InterpreterOptions): AstrologyInterpreter {
  const local = new LocalAstrologyInterpreter();
  if (options?.cloud) {
    return new CloudAstrologyInterpreter(local, options.cloud);
  }
  return local;
}
