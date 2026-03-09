#include "opt_unroll.h"
#include "ti_ble_config.h"
#include <ti/bleapp/ble_app_util/inc/bleapputil_api.h>

/* Forward declarations for module start functions */
extern bStatus_t Peripheral_start(void);
extern bStatus_t Broadcaster_start(void);
extern bStatus_t Central_start(void);
extern bStatus_t Observer_start(void);
extern bStatus_t Connection_start(void);
extern bStatus_t Pairing_start(void);
extern bStatus_t Data_start(void);
extern bStatus_t DevInfo_start(void);
extern bStatus_t SimpleGatt_start(void);

__attribute__((noinline))
void opt_unroll_init_modules(void)
{
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( PERIPHERAL_CFG ) )
    (void)Peripheral_start();
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( BROADCASTER_CFG ) )
    (void)Broadcaster_start();
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( CENTRAL_CFG ) )
    (void)Central_start();
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( OBSERVER_CFG ) )
    (void)Observer_start();
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( PERIPHERAL_CFG | CENTRAL_CFG ) )
    (void)Connection_start();
    (void)Pairing_start();
    (void)Data_start();
    (void)DevInfo_start();
    (void)SimpleGatt_start();
#endif
}
