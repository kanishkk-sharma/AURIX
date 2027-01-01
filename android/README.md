# AURIX mobile (0.9)
Create the Expo project outside this folder, then use this App.tsx:

    npx create-expo-app@latest aurix-mobile --template blank-typescript
    cd aurix-mobile
    npx expo install expo-secure-store expo-speech react-native-safe-area-context expo-audio expo-image-picker expo-notifications
    copy ..\AURIX\android\App.tsx App.tsx    # adjust the path
    npx expo start

Reminders: type "remind me in 10 minutes to stretch".
