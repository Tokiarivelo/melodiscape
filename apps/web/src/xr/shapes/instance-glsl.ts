/**
 * GLSL names for "this instance", the same for an `InstancedMesh` and a `BatchedMesh` (the headset tier draws every model
 * of a kind with one BatchedMesh, see `views/instance-batch.ts`). Prepend `MW_INSTANCE_GLSL` to a vertex shader, then use
 * `MW_INSTANCED`, `MW_INSTANCE_MATRIX` (mat4), `MW_INSTANCE_ID` (float) and `MW_INSTANCE_COLOR` (vec3) at or after
 * `#include <begin_vertex>` (three declares `batchingMatrix` in `batching_vertex`, before it). Guarded: safe to prepend twice.
 */
export const MW_INSTANCE_GLSL = /* glsl */ `
#ifndef MW_INSTANCE_GLSL
#define MW_INSTANCE_GLSL
#if defined( USE_INSTANCING )
  #define MW_INSTANCED
  #define MW_INSTANCE_MATRIX instanceMatrix
  #define MW_INSTANCE_ID float( gl_InstanceID )
#elif defined( USE_BATCHING )
  #define MW_INSTANCED
  #define MW_INSTANCE_MATRIX batchingMatrix
  #define MW_INSTANCE_ID getIndirectIndex( gl_DrawID )
#endif
#if defined( USE_INSTANCING_COLOR )
  #define MW_INSTANCE_COLOR instanceColor.rgb
#elif defined( USE_BATCHING_COLOR )
  #define MW_INSTANCE_COLOR getBatchingColor( getIndirectIndex( gl_DrawID ) ).rgb
#endif
#endif
`;
