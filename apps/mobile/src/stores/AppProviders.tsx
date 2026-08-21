/**
 * AppProviders — composes the data + API context layers in the correct order:
 *
 *   RepositoryProvider            (persistence seam)
 *     └ PreferencesProvider       (loads prefs; derives effective API base URL)
 *         └ ApiProvider           (configured from that base URL)
 *             └ ProfilesProvider  (birth profiles)
 *                 └ ChartsProvider (saved charts)
 *                     └ ConversationsProvider (Ask Astrova history)
 *
 * Theme / SafeArea / gesture-handler wrap this from the app root layout.
 * `repositories` can be injected for tests or a future cloud backend.
 */
import React from 'react';
import { ApiProvider } from '@/api';
import { RepositoryProvider, type Repositories } from '@/repositories';
import { PreferencesProvider, usePreferences } from './PreferencesStore';
import { ProfilesProvider } from './ProfilesStore';
import { ChartsProvider } from './ChartsStore';
import { ConversationsProvider } from './ConversationsStore';

function ApiFromPreferences({ children }: { children: React.ReactNode }) {
  const { effectiveApiBaseUrl } = usePreferences();
  return <ApiProvider baseUrl={effectiveApiBaseUrl}>{children}</ApiProvider>;
}

export interface AppProvidersProps {
  children: React.ReactNode;
  repositories?: Repositories;
}

export function AppProviders({ children, repositories }: AppProvidersProps) {
  return (
    <RepositoryProvider repositories={repositories}>
      <PreferencesProvider>
        <ApiFromPreferences>
          <ProfilesProvider>
            <ChartsProvider>
              <ConversationsProvider>{children}</ConversationsProvider>
            </ChartsProvider>
          </ProfilesProvider>
        </ApiFromPreferences>
      </PreferencesProvider>
    </RepositoryProvider>
  );
}
