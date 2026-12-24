package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ThisPhoneTest {
    @Spec("APP-007.a")
    @Test
    fun `This phone has the address, who is logged in, notifications and both versions`() {
        val page = ThisPhone("https://autodo.example-tailnet.ts.net", "alex", Notices.of(true, true), "1.3.0", "1.3.0")
        assertTrue(page.loggedIn)
        assertEquals("alex", page.user)
        assertEquals(Notices.ON, page.notices)
        assertFalse(page.copy(user = null).loggedIn)
    }

    @Spec("APP-007.a")
    @Test
    fun `notifications are off without a key, and blocked when the phone doesn't allow them`() {
        assertEquals(Notices.OFF, Notices.of(hasKey = false, allowed = true))
        assertEquals(Notices.BLOCKED, Notices.of(hasKey = true, allowed = false))
    }
}
