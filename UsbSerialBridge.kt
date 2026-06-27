plugins {
    id 'com.android.application'
    id 'kotlin-android'
    id 'com.chaquo.python'
}

android {
    namespace 'com.mainsailmobile'
    compileSdk 34

    defaultConfig {
        applicationId "com.mainsailmobile"
        minSdk 26
        targetSdk 34
        versionCode 1
        versionName "0.1.0"

        ndk {
            // ARM64 for modern phones; add x86_64 for emulator testing
            abiFilters "arm64-v8a", "x86_64"
        }

        python {
            version "3.11"
            pip {
                // Moonraker / Klipper dependencies
                install "tornado"
                install "aiohttp"
                install "aiohttp-cors"
                install "pyserial"
                install "Pillow"
                install "lmdb"
                install "streaming-form-data"
                install "distro"
                install "inotify-simple"
                install "libnacl"
                install "paho-mqtt"
                install "zeroconf"
                install "preprocess-cancellation"
                install "jinja2"
                install "dbus-next"
            }
        }
    }

    buildTypes {
        release {
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }
        debug {
            applicationIdSuffix ".debug"
            versionNameSuffix "-debug"
        }
    }

    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = '17'
    }

    buildFeatures {
        viewBinding true
    }

    // Compile pty_helper.cpp via NDK
    externalNativeBuild {
        cmake {
            path "src/main/cpp/CMakeLists.txt"
            version "3.22.1"
        }
    }
}

dependencies {
    // Kotlin / Coroutines
    implementation "org.jetbrains.kotlin:kotlin-stdlib:$kotlin_version"
    implementation "org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3"

    // Android core
    implementation "androidx.core:core-ktx:1.12.0"
    implementation "androidx.appcompat:appcompat:1.6.1"
    implementation "com.google.android.material:material:1.11.0"
    implementation "androidx.constraintlayout:constraintlayout:2.1.4"
    implementation "androidx.lifecycle:lifecycle-service:2.7.0"
    implementation "androidx.lifecycle:lifecycle-runtime-ktx:2.7.0"

    // USB Serial
    implementation "com.github.mik3y:usb-serial-for-android:3.7.0"

    // Preferences
    implementation "androidx.preference:preference-ktx:1.2.1"
}
