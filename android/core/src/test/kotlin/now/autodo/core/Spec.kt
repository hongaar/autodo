package now.autodo.core

/** The scenarios a test covers, read by `tools.spec_trace` (SPT-002.d). Literal ids only. */
@kotlin.annotation.Target(AnnotationTarget.FUNCTION)
@Retention(AnnotationRetention.SOURCE)
annotation class Spec(vararg val ids: String)
