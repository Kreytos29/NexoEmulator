// App vacía solo para las pruebas instrumentadas del launcher (se instala y desinstala sola).
plugins { alias(libs.plugins.android.application) }

android {
    namespace = "com.nexoemulator.dummy"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.nexoemulator.dummy"
        minSdk = 33
        targetSdk = 35
        versionCode = 1
        versionName = "1"
    }
}
