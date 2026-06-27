name: Build APK

on:
  push:
    branches: [ main, dev ]
  pull_request:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'
          cache: gradle

      - name: Set up Android SDK
        uses: android-actions/setup-android@v3

      - name: Install NDK
        run: |
          sdkmanager "ndk;26.1.10909125" "cmake;3.22.1"

      # The nginx binary and Mainsail static files are NOT committed to the repo
      # (binary blobs). CI creates placeholder dirs so the build doesn't fail.
      # A real release build would pull these from a separate release artifact.
      - name: Create asset placeholders
        run: |
          mkdir -p app/src/main/assets/nginx
          mkdir -p app/src/main/assets/mainsail
          mkdir -p app/src/main/assets/klipper/klippy
          mkdir -p app/src/main/assets/moonraker/moonraker

          # Minimal stub so Chaquopy asset scan doesn't error
          echo "# placeholder" > app/src/main/assets/klipper/klippy/klippy.py
          echo "# placeholder" > app/src/main/assets/moonraker/moonraker/moonraker.py
          echo "<html></html>" > app/src/main/assets/mainsail/index.html

          # nginx binary stub (non-executable placeholder)
          echo "placeholder" > app/src/main/assets/nginx/nginx
          cp app/src/main/assets/nginx/nginx.conf app/src/main/assets/nginx/nginx.conf || true

      - name: Grant execute permission to gradlew
        run: chmod +x gradlew

      - name: Build debug APK
        run: ./gradlew assembleDebug --no-daemon --stacktrace

      - name: Upload APK artifact
        uses: actions/upload-artifact@v4
        with:
          name: mainsail-mobile-debug
          path: app/build/outputs/apk/debug/app-debug.apk
          retention-days: 14

  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'
          cache: gradle
      - name: Create asset placeholders
        run: |
          mkdir -p app/src/main/assets/{nginx,mainsail,klipper/klippy,moonraker/moonraker}
          echo "" > app/src/main/assets/klipper/klippy/klippy.py
          echo "" > app/src/main/assets/moonraker/moonraker/moonraker.py
          echo "<html></html>" > app/src/main/assets/mainsail/index.html
          echo "" > app/src/main/assets/nginx/nginx
      - name: Run lint
        run: ./gradlew lint --no-daemon
      - name: Upload lint report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: lint-report
          path: app/build/reports/lint-results-debug.html
