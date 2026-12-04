/******************************************************************************

@file  BLEAppUtil_task.c

@brief This file contains the BLEAppUtil module task function and related
       functionality

Group: WCS, BTS
$Target Device: DEVICES $

******************************************************************************
$License: BSD3 2022 $
******************************************************************************
$Release Name: PACKAGE NAME $
$Release Date: PACKAGE RELEASE DATE $
*****************************************************************************/


/*********************************************************************
 * INCLUDES
 */
#include <ti/bleapp/ble_app_util/inc/bleapputil_api.h>
#include <ti/bleapp/ble_app_util/inc/bleapputil_internal.h>

/*********************************************************************
 * MACROS
 */


/*********************************************************************
* CONSTANTS
*/
// Task configuration
#define appTaskStack            NULL
#define BLEAPPUTIL_QUEUE_EVT    0x40000000
#define EVENT_PEND_FOREVER      0xFFFFFFFF

/*********************************************************************
* TYPEDEFS
*/

/*********************************************************************
* GLOBAL VARIABLES
*/

/*********************************************************************
* LOCAL VARIABLES
*/

/*********************************************************************
* LOCAL FUNCTIONS
*/
void *BLEAppUtil_Task(void *arg);
static void BLEAppUtil_handleStackCbEvt(BLEAppUtil_msgHdr_t *pMsgData);
static void BLEAppUtil_handleAdvCbEvt(BLEAppUtil_msgHdr_t *pMsgData);
static void BLEAppUtil_handleScanCbEvt(BLEAppUtil_msgHdr_t *pMsgData);
static void BLEAppUtil_handleCallInContextEvt(BLEAppUtil_msgHdr_t *pMsgData);
static void BLEAppUtil_freeMsgData(BLEAppUtil_msgHdr_t *pMsgData, bool freeMsg);

/*********************************************************************
 * EXTERN FUNCTIONS
*/

/*********************************************************************
* CALLBACKS
*/

/*********************************************************************
 * PUBLIC FUNCTIONS
 */

/*********************************************************************
* LOCAL FUNCTIONS
*/

/*********************************************************************
 * @fn      BLEAppUtil_createBLEAppUtilTask
 *
 * @brief   Create the BLEAppUtil task.
 *
 * @return  SUCCESS, otherwise retVal error.
 */
int BLEAppUtil_createBLEAppUtilTask(void)
{
    int retVal = 0;
    pthread_attr_t param_attribute;
    struct sched_param param;

    retVal =  pthread_attr_init(&param_attribute);
    param.sched_priority = BLEAppUtilLocal_GeneralParams->taskPriority;

    retVal |= pthread_attr_setschedparam(&param_attribute, &param);
    retVal |= pthread_attr_setstack(&param_attribute, appTaskStack, BLEAppUtilLocal_GeneralParams->taskStackSize);
    retVal |= pthread_attr_setdetachstate(&param_attribute, PTHREAD_CREATE_DETACHED);

    retVal |= pthread_create(&BLEAppUtil_theardEntity.threadId,
                             &param_attribute,
                             &BLEAppUtil_Task,
                             NULL);
    return retVal;
}

/*********************************************************************
 * @fn      BLEAppUtil_enqueueMsg
 *
 * @brief   Enqueue the message from the BLE stack to the application queue.
 *
 * @param   event - message event.
 * @param   pData - pointer to the message from BLE stack.
 *
 * @return  SUCCESS   - message was enqueued successfully
 * @return  otherwise - error value is returned
 */
status_t BLEAppUtil_enqueueMsg(uint8_t event, void *pData)
{
    int8_t status = SUCCESS;
    BLEAppUtil_appEvt_t msg;

    // Check if the queue is valid
    if (BLEAppUtil_theardEntity.queueHandle == (mqd_t)-1)
    {
        return(bleNotReady);
    }

    msg.event = event;
    msg.pData = pData;

    // Send the msg to the application queue
    status = mq_send(BLEAppUtil_theardEntity.queueHandle,(char*)&msg,sizeof(msg),1);

    return status;
}

/*********************************************************************
 * @fn      BLEAppUtil_handleStackCbEvt
 *
 * @brief   Dispatches a BLEAPPUTIL_EVT_STACK_CALLBACK message to the
 *          appropriate per-event-type processing function and performs
 *          packet-specific cleanup for HCI_CTRL_TO_HOST_EVENT.
 *
 * @param   pMsgData - pointer to the stack callback message header
 *
 * @return  None
 */
static void BLEAppUtil_handleStackCbEvt(BLEAppUtil_msgHdr_t *pMsgData)
{
    switch (pMsgData->event)
    {
        case GAP_MSG_EVENT:
            BLEAppUtil_processGAPEvents(pMsgData);
            break;

        case GATT_MSG_EVENT:
            BLEAppUtil_processGATTEvents(pMsgData);
            break;

        case L2CAP_DATA_EVENT:
            BLEAppUtil_processL2CAPDataMsg(pMsgData);
            break;

        case L2CAP_SIGNAL_EVENT:
            BLEAppUtil_processL2CAPSignalEvents(pMsgData);
            break;

        case HCI_GAP_EVENT_EVENT:
            BLEAppUtil_processHCIGAPEvents(pMsgData);
            break;

        case HCI_DATA_EVENT:
            BLEAppUtil_processHCIDataEvents(pMsgData);
            break;

        case HCI_SMP_EVENT_EVENT:
            BLEAppUtil_processHCISMPEvents(pMsgData);
            break;

        case HCI_SMP_META_EVENT_EVENT:
            BLEAppUtil_processHCISMPMetaEvents(pMsgData);
            break;

        case HCI_CTRL_TO_HOST_EVENT:
        {
            BLEAppUtil_processHCICTRLToHostEvents(pMsgData);
            hciPacket_t *pBuf = (hciPacket_t *)pMsgData;
            switch (pBuf->pData[0])
            {
                case HCI_ACL_DATA_PACKET:
                case HCI_SCO_DATA_PACKET:
                    BM_free(pBuf->pData);
                default:
                    break;
            }
            break;
        }

        default:
            break;
    }
}

/*********************************************************************
 * @fn      BLEAppUtil_handleAdvCbEvt
 *
 * @brief   Processes a BLEAPPUTIL_EVT_ADV_CB_EVENT message and frees
 *          the payload buffer when the event is not an insufficient-memory
 *          notification and a buffer is present.
 *
 * @param   pMsgData - pointer to the message header
 *                     (cast internally to BLEAppUtil_AdvEventData_t)
 *
 * @return  None
 */
static void BLEAppUtil_handleAdvCbEvt(BLEAppUtil_msgHdr_t *pMsgData)
{
    BLEAppUtil_AdvEventData_t *pAdvData = (BLEAppUtil_AdvEventData_t *)pMsgData;

    BLEAppUtil_processAdvEventMsg(pMsgData);

    if (pAdvData->event != BLEAPPUTIL_ADV_INSUFFICIENT_MEMORY && pAdvData->pBuf)
    {
        BLEAppUtil_free(pAdvData->pBuf);
    }
}

/*********************************************************************
 * @fn      BLEAppUtil_handleScanCbEvt
 *
 * @brief   Processes a BLEAPPUTIL_EVT_SCAN_CB_EVENT message and frees
 *          the advertising-report data pointer and the payload buffer
 *          when applicable.
 *
 * @param   pMsgData - pointer to the message header
 *                     (cast internally to BLEAppUtil_ScanEventData_t)
 *
 * @return  None
 */
static void BLEAppUtil_handleScanCbEvt(BLEAppUtil_msgHdr_t *pMsgData)
{
    BLEAppUtil_ScanEventData_t *pScanData = (BLEAppUtil_ScanEventData_t *)pMsgData;

    BLEAppUtil_processScanEventMsg(pMsgData);

    if (pScanData->event == BLEAPPUTIL_ADV_REPORT && pScanData->pBuf->pAdvReport.pData)
    {
        BLEAppUtil_free(pScanData->pBuf->pAdvReport.pData);
    }
    if (pScanData->event != BLEAPPUTIL_SCAN_INSUFFICIENT_MEMORY && pScanData->pBuf)
    {
        BLEAppUtil_free(pScanData->pBuf);
    }
}

/*********************************************************************
 * @fn      BLEAppUtil_handleCallInContextEvt
 *
 * @brief   Handles a BLEAPPUTIL_EVT_CALL_IN_BLEAPPUTIL_CONTEXT event
 *          by invoking the requested callback and freeing associated
 *          data when it is not NULL.
 *
 * @param   pMsgData - pointer to the message header
 *                     (cast internally to BLEAppUtil_CallbackToInvoke_t)
 *
 * @return  None
 */
static void BLEAppUtil_handleCallInContextEvt(BLEAppUtil_msgHdr_t *pMsgData)
{
    BLEAppUtil_CallbackToInvoke_t *pCb = (BLEAppUtil_CallbackToInvoke_t *)pMsgData;

    pCb->callback(pCb->data);

    if (pCb->data != NULL)
    {
        BLEAppUtil_free(pCb->data);
    }
}

/*********************************************************************
 * @fn      BLEAppUtil_freeMsgData
 *
 * @brief   Frees the message data after event dispatch, selecting the
 *          appropriate deallocation path based on whether the message
 *          originated from the BLE stack callback (freeMsg=TRUE, uses
 *          BLEAppUtil_freeMsg) or was allocated by the application
 *          (freeMsg=FALSE, uses BLEAppUtil_free).
 *
 * @param   pMsgData - pointer to the message data to free (may be NULL)
 * @param   freeMsg  - TRUE to use BLEAppUtil_freeMsg, FALSE to use
 *                     BLEAppUtil_free
 *
 * @return  None
 */
static void BLEAppUtil_freeMsgData(BLEAppUtil_msgHdr_t *pMsgData, bool freeMsg)
{
    if (pMsgData && freeMsg)
    {
        BLEAppUtil_freeMsg(pMsgData);
    }
    else if (pMsgData)
    {
        BLEAppUtil_free(pMsgData);
    }
}

/*********************************************************************
 * @fn      BLEAppUtil_Task
 *
 * @brief   The BLEAppUtil task function.
 *          This function registers to get stack events, call the stack
 *          initializing function and process the events that are
 *          enqueued to it's queue.
 *          Note: The data is freed in this function, the application
 *                needs to copy the data in order to save it in order
 *                to use it outside the event handler of the application.
 *
 * @return  None
 */
void *BLEAppUtil_Task(void *arg)
{
    // Register to the stack and create queue and event
    BLEAppUtil_stackRegister();

    // Init the ble stack
    BLEAppUtil_stackInit();

    // Application main loop
    for (;;)
    {
        BLEAppUtil_appEvt_t pAppEvt;

        // wait until receive queue message
        if (mq_receive(BLEAppUtil_theardEntity.queueHandle, (char*)&pAppEvt, sizeof(pAppEvt), NULL) > 0)
        {
            BLEAppUtil_msgHdr_t *pMsgData = (BLEAppUtil_msgHdr_t *)pAppEvt.pData;
            bool freeMsg = FALSE;

            switch (pAppEvt.event)
            {
              case BLEAPPUTIL_EVT_STACK_CALLBACK:
                  // BLEAppUtil_freeMsg must be used to free stack callback messages
                  freeMsg = TRUE;
                  BLEAppUtil_handleStackCbEvt(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_ADV_CB_EVENT:
                  BLEAppUtil_handleAdvCbEvt(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_SCAN_CB_EVENT:
                  BLEAppUtil_handleScanCbEvt(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_PAIRING_STATE_CB:
                  BLEAppUtil_processPairStateMsg(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_PASSCODE_NEEDED_CB:
                  BLEAppUtil_processPasscodeMsg(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_CONN_EVENT_CB:
                  BLEAppUtil_processConnEventMsg(pMsgData);
                  break;

              case BLEAPPUTIL_EVT_CALL_IN_BLEAPPUTIL_CONTEXT:
                  BLEAppUtil_handleCallInContextEvt(pMsgData);
                  break;

              default:
                  break;
            }

            BLEAppUtil_freeMsgData(pMsgData, freeMsg);
        }
    }
}

/////////////////////////////////////////////////////////////////////////
// Help functions
/////////////////////////////////////////////////////////////////////////

/*********************************************************************
 * @fn      BLEAppUtil_convertBdAddr2Str
 *
 * @brief   Convert Bluetooth address to string.
 *
 * @param   pAddr - BD address
 *
 * @return  BD address as a string
 */
char *BLEAppUtil_convertBdAddr2Str(uint8_t *pAddr)
{
    uint8_t     charCnt;
    char        hex[] = "0123456789ABCDEF";
    static char str[(2*B_ADDR_LEN)+3];
    char        *pStr = str;

    *pStr++ = '0';
    *pStr++ = 'x';

    // Start from end of addr
    pAddr += B_ADDR_LEN;

    for (charCnt = B_ADDR_LEN; charCnt > 0; charCnt--)
    {
        *pStr++ = hex[*--pAddr >> 4];
        *pStr++ = hex[*pAddr & 0x0F];
    }
  *pStr = 0;

    return str;
}
