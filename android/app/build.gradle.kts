plugins {
    id("com.android.application")
}

// Upload-key settings come from the environment so no secret lives in the repo.
val keystorePath: String? = System.getenv("SLEEPWHEEL_KEYSTORE")

android {
    namespace = "us.ninosh.sleepwheel"
    compileSdk = 36
    buildToolsVersion = "36.0.0"

    defaultConfig {
        applicationId = "us.ninosh.sleepwheel"
        minSdk = 26
        targetSdk = 36 // Play requires API 36 for new apps since 2026-08-31
        versionCode = 3
        versionName = "1.2"
    }

    signingConfigs {
        if (keystorePath != null) {
            create("upload") {
                storeFile = file(keystorePath)
                storePassword = System.getenv("SLEEPWHEEL_STORE_PASS")
                keyAlias = System.getenv("SLEEPWHEEL_KEY_ALIAS")
                keyPassword = System.getenv("SLEEPWHEEL_KEY_PASS")
            }
        }
    }

    buildTypes {
        release {
            if (keystorePath != null) signingConfig = signingConfigs.getByName("upload")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
