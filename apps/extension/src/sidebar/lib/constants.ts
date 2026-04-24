export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'https://api.linguadoc.app';

export const AUTH_TOKEN_KEY = 'linguadoc:auth_token';
export const USER_LANG_KEY = 'linguadoc:user_lang';
export const ONBOARDING_SEEN_KEY = 'linguadoc:onboarded_v1';
