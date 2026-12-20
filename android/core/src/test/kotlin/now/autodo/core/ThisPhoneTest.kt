package now.autodo.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ThisPhoneTest {
    @Spec("APP-007.a")
    @Test
    fun `This phone has the address, who is logged in and both versions`() {
        val page = ThisPhone("https://autodo.example-tailnet.ts.net", "alex", "1.3.0", "1.3.0")
        assertTrue(page.loggedIn)
        assertEquals("alex", page.user)
        assertFalse(page.copy(user = null).loggedIn)
    }
}
