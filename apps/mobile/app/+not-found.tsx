/**
 * Fallback route for any unmatched path.
 */
import React from 'react';
import { Stack, useRouter } from 'expo-router';
import { Screen, EmptyState, SignGlyph } from '@/components';

export default function NotFoundScreen() {
  const router = useRouter();
  return (
    <>
      <Stack.Screen options={{ title: 'Not found' }} />
      <Screen>
        <EmptyState
          icon={<SignGlyph sign={null} size={40} />}
          title="Lost in the stars"
          message="That screen doesn’t exist."
          actionLabel="Back to charts"
          onAction={() => router.replace('/')}
        />
      </Screen>
    </>
  );
}
