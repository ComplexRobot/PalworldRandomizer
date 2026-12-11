#include <pthread.h>
#include <stdint.h>

uint32_t __wrap_SystemNative_TryGetUInt32OSThreadId(void)
{
    uint32_t id = (uint32_t)(uintptr_t)pthread_self();
    return id != 0 ? id : UINT32_MAX;
}
