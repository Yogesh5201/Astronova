/**
 * Ask Astrova feature barrel — the presentational + pure pieces of the
 * free-form question experience.
 *
 *   import { MessageItem, Composer, FollowUps, nextContext } from '@/features/ask';
 *
 * These are display-only components and headless helpers. The actual answering
 * happens in `@/features/interpreter` (offline, authoritative); the route
 * screens under `app/` wire persistence (ConversationsStore) to this layer.
 */
export { AnswerView, type AnswerViewProps } from './AnswerView';
export { FollowUps, type FollowUpsProps } from './FollowUps';
export { MessageItem, type MessageItemProps } from './MessageItem';
export { Composer, type ComposerProps } from './Composer';
export { nextContext, buildContextFromHistory, MAX_RECENT_AREAS } from './context';
