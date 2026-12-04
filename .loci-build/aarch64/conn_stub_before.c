/* BEFORE: Connection_removeConnInfo without Connection_validateConnList */

#include <stdint.h>
#include <string.h>

#define MAX_NUM_BLE_CONNS       8
#define LINKDB_CONNHANDLE_INVALID 0xFFFF
#define LL_INACTIVE_CONNECTIONS  0xFFFF
#define B_ADDR_LEN              6

typedef struct {
    uint8_t peerAddress[B_ADDR_LEN];
} BLEAppUtil_BDaddr;

typedef struct {
    uint16_t connHandle;
    BLEAppUtil_BDaddr peerAddress;
} App_connInfo;

static App_connInfo connectionConnList[MAX_NUM_BLE_CONNS];

static __attribute__((noinline, noclone)) uint8_t Connection_removeConnInfo(uint16_t connHandle)
{
    uint8_t i = 0;
    uint8_t index = 0;
    uint8_t maxNumConn = MAX_NUM_BLE_CONNS;

    for (i = 0; i < maxNumConn; i++)
    {
        if (connectionConnList[i].connHandle == connHandle)
        {
            connectionConnList[i].connHandle = LINKDB_CONNHANDLE_INVALID;
            break;
        }
    }

    index = i;

    for (i = 0; i < maxNumConn - 1; i++)
    {
        if (connectionConnList[i].connHandle == LINKDB_CONNHANDLE_INVALID &&
            connectionConnList[i + 1].connHandle == LINKDB_CONNHANDLE_INVALID)
        {
            break;
        }
        if (connectionConnList[i].connHandle == LINKDB_CONNHANDLE_INVALID &&
            connectionConnList[i + 1].connHandle != LINKDB_CONNHANDLE_INVALID)
        {
            memmove(&connectionConnList[i], &connectionConnList[i+1], sizeof(App_connInfo));
            connectionConnList[i + 1].connHandle = LINKDB_CONNHANDLE_INVALID;
        }
    }

    return index;
}

int main(void)
{
    for (int i = 0; i < MAX_NUM_BLE_CONNS; i++)
        connectionConnList[i].connHandle = (uint16_t)i;
    volatile uint16_t handle = 3;
    return (int)Connection_removeConnInfo(handle);
}
