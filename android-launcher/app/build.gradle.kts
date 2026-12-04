plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.nexoemulator.launcher"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.nexoemulator.launcher"
        minSdk = 33
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true }
    testOptions { unitTests.isReturnDefaultValues = true }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)

    testImplementation(libs.junit)

    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.test.runner)
    androidTestImplementation(libs.androidx.test.core)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
}

// El APK de :dummy viaja dentro de las pruebas instrumentadas (assets) para instalarlo desde la prueba.
val dummyAssetsDir = layout.buildDirectory.dir("generated/dummyAssets")
val copyDummyApk by tasks.registering(Copy::class) {
    dependsOn(":dummy:assembleDebug")
    from(project(":dummy").layout.buildDirectory.file("outputs/apk/debug/dummy-debug.apk"))
    into(dummyAssetsDir)
    rename { "dummy.apk" }
}
android.sourceSets.getByName("androidTest").assets.srcDir(dummyAssetsDir)
tasks.matching { it.name == "mergeDebugAndroidTestAssets" }.configureEach { dependsOn(copyDummyApk) }
