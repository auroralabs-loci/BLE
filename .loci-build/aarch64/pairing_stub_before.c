/* BEFORE: Pairing_pairStateHandler — original, minimal branching */

#include <stdint.h>
#include <string.h>

#define MAX_NUM_BLE_CONNS           8
#define LINKDB_CONNHANDLE_INVALID   0xFFFF
#define LL_INACTIVE_CONNECTIONS     0xFFFF
#define B_ADDR_LEN                  6
#define SUCCESS                     0
#define ADDRTYPE_PUBLIC_ID          4
#define ADDRTYPE_RANDOM_ID          5

#define BLEAPPUTIL_PAIRING_STATE_STARTED    0
#define BLEAPPUTIL_PAIRING_STATE_COMPLETE   1
#define BLEAPPUTIL_PAIRING_STATE_ENCRYPTED  2
#define BLEAPPUTIL_PAIRING_STATE_BOND_SAVED 3

typedef uint32_t uint32;
typedef uint8_t  bStatus_t;

typedef struct { uint8_t peerAddress[B_ADDR_LEN]; } BLEAppUtil_BDaddr;
typedef struct { uint16_t connHandle; BLEAppUtil_BDaddr peerAddress; } App_connInfo;
typedef struct { uint16_t connHandle; uint8_t status; } BLEAppUtil_PairStateData_t;
typedef struct { uint8_t addrType; uint8_t addr[B_ADDR_LEN]; uint8_t addrPriv[B_ADDR_LEN]; } linkDBInfo_t;
typedef struct {} BLEAppUtil_msgHdr_t;

static App_connInfo connectionConnList[MAX_NUM_BLE_CONNS];

static void MenuModule_printf(int row, int col, const char *fmt, ...) { (void)row; (void)col; (void)fmt; }
static bStatus_t linkDB_GetInfo(uint16_t h, linkDBInfo_t *i) { (void)h; (void)i; return SUCCESS; }
static App_connInfo *Connection_getConnList(void) { return connectionConnList; }
static uint16_t Connection_getConnIndex(uint16_t h) {
    for (uint8_t i = 0; i < MAX_NUM_BLE_CONNS; i++)
        if (connectionConnList[i].connHandle == h) return i;
    return LL_INACTIVE_CONNECTIONS;
}
static int osal_isbufset(uint8_t *buf, uint8_t val, uint8_t len) {
    for (uint8_t i = 0; i < len; i++) if (buf[i] != val) return 0;
    return 1;
}

__attribute__((noinline, noclone))
void Pairing_pairStateHandler(uint32 event, BLEAppUtil_msgHdr_t *pMsgData)
{
    switch(event)
    {
        case BLEAPPUTIL_PAIRING_STATE_STARTED:
        {
            MenuModule_printf(0, 0, "Pairing Status: Started - connHandle=%d status=%d",
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle,
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->status);
            break;
        }
        case BLEAPPUTIL_PAIRING_STATE_COMPLETE:
        {
            MenuModule_printf(0, 0, "Pairing Status: Complete - connHandle=%d status=%d",
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle,
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->status);

            linkDBInfo_t linkInfo;
            App_connInfo *connList = Connection_getConnList();
            if (linkDB_GetInfo(((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle, &linkInfo) == SUCCESS)
            {
                if ((linkInfo.addrType == ADDRTYPE_PUBLIC_ID ||
                     linkInfo.addrType == ADDRTYPE_RANDOM_ID) &&
                     !osal_isbufset(linkInfo.addrPriv, 0, B_ADDR_LEN))
                {
                    uint8_t connIdx = Connection_getConnIndex(((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle);
                    if (connIdx != LL_INACTIVE_CONNECTIONS)
                    {
                        memcpy(&connList[connIdx].peerAddress, linkInfo.addr, B_ADDR_LEN);
                    }
                }
            }
            break;
        }
        case BLEAPPUTIL_PAIRING_STATE_ENCRYPTED:
        {
            MenuModule_printf(0, 0, "Pairing Status: Encrypted - connHandle=%d status=%d",
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle,
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->status);
            break;
        }
        case BLEAPPUTIL_PAIRING_STATE_BOND_SAVED:
        {
            MenuModule_printf(0, 0, "Pairing Status: Bond saved - connHandle=%d status=%d",
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->connHandle,
                              ((BLEAppUtil_PairStateData_t *)pMsgData)->status);
            break;
        }
        default:
            break;
    }
}

int main(void)
{
    for (int i = 0; i < MAX_NUM_BLE_CONNS; i++)
        connectionConnList[i].connHandle = (uint16_t)i;
    BLEAppUtil_PairStateData_t msg = { .connHandle = 2, .status = SUCCESS };
    volatile uint32 ev = BLEAPPUTIL_PAIRING_STATE_COMPLETE;
    Pairing_pairStateHandler(ev, (BLEAppUtil_msgHdr_t *)&msg);
    return 0;
}
