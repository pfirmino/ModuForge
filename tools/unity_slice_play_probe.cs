if (!UnityEngine.Application.isPlaying || UnityEngine.SceneManagement.SceneManager.GetActiveScene().path != destination)
    throw new System.InvalidOperationException("Expected the assembled scene in Play Mode.");
var player = UnityEngine.GameObject.Find("Player").GetComponent<Character>();
var session = UnityEngine.GameObject.Find("Run Session").GetComponent<LevelRunSession>();
var camera = UnityEngine.Camera.main;
var body = player.GetComponent<UnityEngine.Rigidbody2D>();
var playerCollider = player.GetComponent<UnityEngine.CapsuleCollider2D>();
var obstacle = UnityEngine.GameObject.Find("Obstacle").GetComponent<UnityEngine.BoxCollider2D>();
var keyboard = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>();
var startFrame = UnityEngine.Time.frameCount;
var startAt = UnityEditor.EditorApplication.timeSinceStartup + watchSeconds;
var deadline = startAt + 12;
var startX = player.transform.position.x;
var cameraX = camera.transform.position.x;
float groundedY = 0f, jumpPeak = 0f, maxX = startX;
bool walking = false, jumped = false, released = false, cameraFollowed = false;
bool clearedObstacle = false;
var errors = new System.Collections.Generic.List<string>();
UnityEngine.Application.LogCallback recordError = (message, stack, kind) => {
    if ((kind == UnityEngine.LogType.Error || kind == UnityEngine.LogType.Exception ||
         kind == UnityEngine.LogType.Assert) && errors.Count < 6)
        errors.Add(message);
};
double jumpTime = 0;
UnityEditor.SessionState.EraseString(key);
void Input(params UnityEngine.InputSystem.Key[] keys) {
    UnityEngine.InputSystem.InputSystem.QueueStateEvent(keyboard, new UnityEngine.InputSystem.LowLevel.KeyboardState(keys));
}
UnityEditor.EditorApplication.CallbackFunction tick = null;
tick = () => {
    if (!UnityEngine.Application.isPlaying) {
        UnityEngine.Application.logMessageReceived -= recordError;
        UnityEditor.EditorApplication.update -= tick;
        return;
    }
    try {
        var now = UnityEditor.EditorApplication.timeSinceStartup;
        var pos = player.transform.position;
        maxX = UnityEngine.Mathf.Max(maxX, pos.x);
        if (walking)
            cameraFollowed |= camera.transform.position.x > cameraX + 0.35f;
        if (!walking && now >= startAt && player.isGrounded) {
            groundedY = pos.y;
            jumpPeak = groundedY;
            walking = true;
            Input(UnityEngine.InputSystem.Key.D);
        }
        if (walking && !jumped && pos.x > -2.4f && player.isGrounded) {
            jumped = true;
            jumpTime = now;
            Input(UnityEngine.InputSystem.Key.D, UnityEngine.InputSystem.Key.Space);
        }
        if (jumped) {
            jumpPeak = UnityEngine.Mathf.Max(jumpPeak, pos.y);
            clearedObstacle |= pos.x >= obstacle.bounds.center.x &&
                pos.x <= obstacle.bounds.max.x && playerCollider.bounds.min.y > obstacle.bounds.max.y;
            if (!released && now - jumpTime > 0.32) {
                released = true;
                Input(UnityEngine.InputSystem.Key.D);
            }
        }
        bool victory = session.State == LevelRunState.Victory;
        if (!victory && session.State != LevelRunState.GameOver && now < deadline) return;
        var result = new {
            passed = victory && jumped && jumpPeak > groundedY + 0.55f && cameraFollowed && clearedObstacle && maxX > obstacle.bounds.max.x && errors.Count == 0,
            frames = UnityEngine.Time.frameCount - startFrame, walking, jumped, clearedObstacle, errors,
            horizontalTravel = maxX - startX, jumpHeight = jumpPeak - groundedY, cameraFollowed,
            state = session.State.ToString(), lastPosition = new { x = pos.x, y = pos.y },
            velocity = new { x = body.linearVelocity.x, y = body.linearVelocity.y }
        };
        UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(result));
    } catch (System.Exception error) {
        UnityEditor.SessionState.SetString(key, Newtonsoft.Json.JsonConvert.SerializeObject(new { passed = false, error = error.Message }));
    }
    UnityEngine.Application.logMessageReceived -= recordError;
    UnityEngine.InputSystem.InputSystem.RemoveDevice(keyboard);
    UnityEditor.EditorApplication.update -= tick;
};
UnityEngine.Application.logMessageReceived += recordError;
UnityEditor.EditorApplication.update += tick;
return new { armed = true };
