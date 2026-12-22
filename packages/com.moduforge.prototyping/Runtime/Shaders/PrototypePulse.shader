Shader "ModuForge/Prototype/Pulse"
{
    Properties
    {
        _Color ("Color", Color) = (0.2, 0.8, 1, 1)
        _Speed ("Pulse speed", Range(0.1, 8)) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color;
            float _Speed;
            struct appdata { float4 vertex : POSITION; };
            struct v2f { float4 vertex : SV_POSITION; };
            v2f vert(appdata v)
            {
                v2f o;
                o.vertex = UnityObjectToClipPos(v.vertex);
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float pulse = 0.35 + 0.65 * (0.5 + 0.5 * sin(_Time.y * _Speed * 6.283185));
                return fixed4(_Color.rgb * pulse, 1);
            }
            ENDCG
        }
    }
}
